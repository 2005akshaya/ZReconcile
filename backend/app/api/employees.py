"""Workspace invitations and employee password sessions."""
import hashlib
import re
import secrets
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, SecretStr, field_validator
from sqlalchemy import delete, func, select

from app.core.access import authorize, digest
from app.core.database import get_db
from app.models import AccessKey, EmployeeAccount, EmployeeInvite, User
from app.services.audit import log

router = APIRouter(prefix="/api/auth")
ITERATIONS = 600_000


class Email(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str

    @field_validator("email")
    @classmethod
    def normalize(cls, value):
        email = value.strip().lower()
        if len(email) > 200 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise ValueError("Enter a valid email")
        return email


class Invitation(Email):
    role: Literal["viewer", "reviewer"] = "viewer"


class Login(Email):
    password: SecretStr


class AccessKeyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    access_key: SecretStr

    @field_validator("access_key")
    @classmethod
    def validate_access_key(cls, value):
        key = value.get_secret_value().strip()
        if not 16 <= len(key) <= 128:
            raise ValueError("Use an access key of 16 to 128 characters.")
        return key


class Signup(Login):
    name: str
    code: SecretStr


def encode(password, salt, rounds=ITERATIONS):
    result = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), rounds)
    return f"{rounds}:{salt}:{result.hex()}"


@router.post("/invitations", dependencies=[Depends(authorize)], status_code=201)
def invite(payload: Invitation, response: Response, db=Depends(get_db)):
    owner = db.info["company_id"]
    if db.scalar(select(User.id).where(func.lower(User.email) == payload.email)):
        raise HTTPException(409, "Cannot invite this email. Use a new employee address.")
    code = secrets.token_urlsafe(24)
    expires = datetime.utcnow() + timedelta(hours=24)
    db.execute(delete(EmployeeInvite).where(EmployeeInvite.company_id == owner,
                                            EmployeeInvite.email == payload.email))
    db.add(EmployeeInvite(company_id=owner, email=payload.email, role=payload.role,
                          digest=digest(code), expires_at=expires))
    log(db, "employee_invited", "company", owner, new={"role": payload.role})
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"code": code, "expires_at": expires.isoformat() + "Z"}


@router.post("/signup", status_code=201)
def signup(payload: Signup, db=Depends(get_db)):
    password = payload.password.get_secret_value()
    if not 15 <= len(password) <= 128 or not password.strip():
        raise HTTPException(422, "Use a password of 15 to 128 characters.")
    name = payload.name.strip()
    if not 1 <= len(name) <= 100:
        raise HTTPException(422, "Enter your full name.")
    token = digest(payload.code.get_secret_value().strip())
    valid = (EmployeeInvite.digest == token, EmployeeInvite.email == payload.email,
             EmployeeInvite.expires_at > datetime.utcnow())
    invitation = db.scalar(select(EmployeeInvite).where(*valid))
    if not invitation or db.execute(delete(EmployeeInvite).where(*valid)).rowcount != 1:
        raise HTTPException(400, "Check your invitation code and email, or request a new invitation.")
    user = User(company_id=invitation.company_id, role=invitation.role, email=payload.email)
    db.add(user)
    db.flush()
    db.add(EmployeeAccount(user_id=user.id, name=name, password_hash=encode(password, secrets.token_hex(16))))
    db.info.update(company_id=user.company_id, actor=user.email)
    log(db, "employee_registered", "user", user.id, new={"role": user.role})
    db.commit()
    return {"email": user.email}


@router.post("/login")
def login(payload: Login, response: Response, db=Depends(get_db)):
    password = payload.password.get_secret_value()
    if len(password) > 128:
        raise HTTPException(401, "Email or password incorrect.")
    account = db.scalar(select(EmployeeAccount).join(User).where(User.email == payload.email))
    stored = account.password_hash if account else f"{ITERATIONS}:" + "0" * 32 + ":" + "0" * 64
    rounds, salt, _ = stored.split(":")
    matches = secrets.compare_digest(encode(password, salt, int(rounds)), stored)
    if not matches or not account or not account.enabled:
        raise HTTPException(401, "Email or password incorrect.")
    user = db.get(User, account.user_id)
    token = secrets.token_urlsafe(32)
    db.execute(delete(AccessKey).where(AccessKey.user_id == user.id))
    db.add(AccessKey(user_id=user.id, digest=digest(token),
                     expires_at=datetime.utcnow() + timedelta(hours=8)))
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"token": token, "actor": user.email, "name": account.name,
            "company_id": user.company_id, "role": user.role}


@router.post("/access-key", dependencies=[Depends(authorize)])
def update_access_key(payload: AccessKeyUpdate, request: Request, response: Response, db=Depends(get_db)):
    if db.info["role"] != "admin":
        raise HTTPException(403, "Administrator access required")
    user_id = request.scope["user_id"]
    token = payload.access_key.get_secret_value().strip()
    db.execute(delete(AccessKey).where(AccessKey.user_id == user_id))
    db.add(AccessKey(user_id=user_id, digest=digest(token),
                     expires_at=datetime.utcnow() + timedelta(days=30)))
    log(db, "access_key_updated", "user", user_id)
    db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"updated": True}


@router.post("/logout", dependencies=[Depends(authorize)], status_code=204)
def logout(request: Request, db=Depends(get_db)):
    user_id = request.scope["user_id"]
    if db.get(EmployeeAccount, user_id):
        token = request.headers["authorization"].partition(" ")[2]
        db.execute(delete(AccessKey).where(AccessKey.user_id == user_id, AccessKey.digest == digest(token)))
        db.commit()

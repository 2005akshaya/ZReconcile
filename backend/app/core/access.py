import hashlib
import os
from datetime import datetime

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select

from app.core.database import get_db
from app.models import AccessKey, User, Company

ORIGINS = [v.strip() for v in os.getenv(
    "ZRECONCILE_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if v.strip()]
# Keep the deployed frontend reachable even when an older Render environment
# value does not yet include the production Vercel origin. This is an exact
# origin, not a wildcard, so unknown sites remain blocked by CORS.
if "https://z-reconcile.vercel.app" not in ORIGINS:
    ORIGINS.append("https://z-reconcile.vercel.app")
if any("*" in origin or origin == "null" for origin in ORIGINS):
    raise ValueError("Configure explicit frontend origins")

ROLES = ("admin", "reviewer", "viewer")

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def lookup(db, token):
    return db.scalar(select(User).join(AccessKey).join(Company, Company.id == User.company_id)
                     .where(AccessKey.digest == digest(token), AccessKey.expires_at > datetime.utcnow(),
                            User.role.in_(ROLES)))

def authorize(request: Request, db=Depends(get_db)):
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    user = lookup(db, token) if scheme.lower() == "bearer" and token else None
    if not user:
        raise HTTPException(401, "Valid access key required", headers={"WWW-Authenticate": "Bearer"})
    request.scope.update(user_id=user.id, company_id=user.company_id)
    path = request.scope["route"].path
    if path.startswith("/api/datasets/"):
        if user.company_id != dataset_owner(db) or user.role != "admin":
            raise HTTPException(403, "Dataset access denied")
    elif request.method != "GET" and path not in {"/api/copilot", "/api/copilot/stream", "/api/auth/logout"}:
        review = path.startswith("/api/matches/") or path == "/api/ocr/{document_id}/verify"
        if user.role != "admin" and not (review and user.role == "reviewer"):
            raise HTTPException(403, "Insufficient permissions")
    db.info.update(company_id=user.company_id, actor=user.email, role=user.role)

def dataset_owner(db):
    configured = os.getenv("ZRECONCILE_DATASET_COMPANY")
    if configured:
        return int(configured)
    ids = db.scalars(select(Company.id).limit(2)).all()
    return ids[0] if len(ids) == 1 else None

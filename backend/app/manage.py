"""Local operator console. Never log the issued key."""
import argparse
import secrets
from datetime import datetime, timedelta

from sqlalchemy import delete, inspect, select
from app.core.access import ROLES, digest
from app.core.database import Base, SessionLocal, engine
from app.core.seed import get_company
from app.models import User, Company, AccessKey, EmployeeAccount, EmployeeInvite

def ownership(conn):
    for table in ("audit_logs", "extracted_documents"):
        if "company_id" not in {c["name"] for c in inspect(conn).get_columns(table)}:
            conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN company_id INTEGER REFERENCES companies(id)")
        conn.exec_driver_sql(f"CREATE INDEX IF NOT EXISTS ix_{table}_company_id ON {table}(company_id)")


def require_owner(conn):
    for table in ("audit_logs", "extracted_documents"):
        if conn.dialect.name == "postgresql":
            conn.exec_driver_sql(f"ALTER TABLE {table} ADD CONSTRAINT {table}_owner_required CHECK (company_id IS NOT NULL) NOT VALID")
        else:
            for action in ("INSERT", "UPDATE"):
                conn.exec_driver_sql(f"""
                    CREATE TRIGGER IF NOT EXISTS require_{table}_owner_{action}
                    BEFORE {action} ON {table} WHEN NEW.company_id IS NULL
                    BEGIN SELECT RAISE(ABORT, 'Missing company ownership'); END
                """)
    conn.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_schedule_enabled_last ON schedules(enabled, last_run_at)")


def query_and_status_guards(conn):
    indexes = {
        "bank_transactions": ["company_id,status,transaction_date,id", "company_id,transaction_date,id"],
        "matches": ["transaction_id,id", "status,transaction_id"],
        "approvals": ["match_id"],
        "anomalies": ["company_id,status,anomaly_type", "company_id,created_at,id"],
        "source_files": ["company_id,uploaded_at,id"],
        "audit_logs": ["company_id,created_at,id"],
        "extracted_documents": ["company_id,created_at,id"],
        "exchange_rates": ["company_id,currency,effective_date"],
        "reconciliation_runs": ["company_id,status,completed_at,id"],
    }
    for table, keys in indexes.items():
        for i, columns in enumerate(keys):
            conn.exec_driver_sql(f"CREATE INDEX IF NOT EXISTS ix_page_{table}_{i} ON {table} ({columns})")
    checks = {
        "bank_transactions": "status IN ('matched','potential','unmatched','review')",
        "matches": "status IN ('suggested','approved','rejected','manual_review') AND category IN ('matched','potential','unmatched') AND score BETWEEN 0 AND 100",
        "approvals": "action IN ('approve','reject','review')",
        "schedules": "frequency IN ('daily','weekly','monthly') AND length(trim(name)) > 0",
        "exchange_rates": "rate_to_inr > 0 AND currency IN ('USD','EUR','GBP')",
        "reconciliation_runs": "status IN ('running','completed','failed')",
    }
    import re
    for table, check in checks.items():
        if conn.dialect.name == "postgresql":
            conn.exec_driver_sql(f"ALTER TABLE {table} ADD CONSTRAINT ck_{table}_domain CHECK ({check}) NOT VALID")
        else:
            condition = re.sub(r"\b(status|category|score|action|frequency|name|rate_to_inr|currency)\b", r"NEW.\1", check)
            for op in ("INSERT", "UPDATE"):
                conn.exec_driver_sql(f"""
                    CREATE TRIGGER ck_{table}_{op} BEFORE {op} ON {table}
                    WHEN NOT ({condition})
                    BEGIN SELECT RAISE(ABORT, 'Invalid domain value'); END
                """)


def employee_accounts(conn):
    for model in (EmployeeAccount, EmployeeInvite):
        model.__table__.create(conn, checkfirst=True)


REVISIONS = (ownership, require_owner, query_and_status_guards, employee_accounts)


def upgrade():
    from sqlalchemy import text
    with engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            conn.exec_driver_sql("SELECT pg_advisory_xact_lock(82167342)")
        else:
            conn.exec_driver_sql("BEGIN IMMEDIATE")
        conn.exec_driver_sql("CREATE TABLE IF NOT EXISTS schema_revisions (version INTEGER PRIMARY KEY, applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        applied = list(conn.scalars(text("SELECT version FROM schema_revisions ORDER BY version")))
        if applied != list(range(1, len(applied) + 1)) or len(applied) > len(REVISIONS):
            raise RuntimeError("Unknown or inconsistent schema history")
        if not applied:
            Base.metadata.create_all(conn)
        for version, revision in enumerate(REVISIONS, 1):
            if version not in applied:
                revision(conn)
                conn.execute(text("INSERT INTO schema_revisions(version) VALUES (:version)"), {"version": version})
    with SessionLocal() as db:
        get_company(db)
        for company in db.scalars(select(Company)):
            print(company.id, company.name)

def issue(db, email, company_id, role):
    if not db.get(Company, company_id):
        raise ValueError("Unknown company")
    user = db.scalar(select(User).where(User.email == email))
    if user and db.get(EmployeeAccount, user.id):
        raise ValueError("Employee accounts use password login only")
    if user and user.company_id != company_id:
        raise ValueError("User belongs to another company")
    if not user:
        user = User(email=email, company_id=company_id)
        db.add(user)
    user.role = role
    db.flush()
    db.execute(delete(AccessKey).where(AccessKey.user_id == user.id))
    token = secrets.token_urlsafe(32)
    db.add(AccessKey(digest=digest(token), user_id=user.id,
                     expires_at=datetime.utcnow() + timedelta(days=30)))
    db.commit()
    return token

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("upgrade")
    create = commands.add_parser("issue")
    create.add_argument("email")
    create.add_argument("company", type=int)
    create.add_argument("role", choices=ROLES)
    commands.add_parser("revoke").add_argument("email")
    args = parser.parse_args()
    with SessionLocal() as db:
        if args.command == "upgrade":
            upgrade()
        elif args.command == "issue":
            print(issue(db, args.email, args.company, args.role))
        else:
            user = db.scalar(select(User).where(User.email == args.email))
            if user:
                account = db.get(EmployeeAccount, user.id)
                if account:
                    account.enabled = False
                db.execute(delete(AccessKey).where(AccessKey.user_id == user.id))
            db.execute(delete(EmployeeInvite).where(EmployeeInvite.email == args.email.lower()))
            db.commit()

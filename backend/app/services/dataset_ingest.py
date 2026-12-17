from pathlib import Path
from sqlalchemy.orm import Session

from app.core.config import BASE_DIR
from app.core.access import dataset_owner
from app.services.imports import import_csv
from app.core.guard import MAX_BYTES

TABULAR = {"csv", "json", "xlsx", "xls"}
CATEGORY_ALIASES = {"bank_statements": "bank_statements", "client_invoices": "client_invoices", "vendor_invoices": "vendor_invoices", "payroll": "payroll", "saas_subscriptions": "saas_subscriptions", "employee_expenses": "employee_expenses"}

def ingest_dataset_folder(db: Session, root: Path | None = None) -> dict:
    root = root or BASE_DIR.parent / "datasets"
    owner = dataset_owner(db)
    if not owner or db.info.get("company_id", owner) != owner:
        raise ValueError("Dataset company not configured")
    db.info["company_id"] = owner
    imported, skipped, errors = [], [], []
    if not root.is_dir():
        return {"root": str(root), "imported": imported, "skipped": skipped, "errors": ["datasets directory does not exist"]}
    for category_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        category = CATEGORY_ALIASES.get(category_dir.name)
        if not category:
            continue
        for path in sorted(category_dir.rglob("*")):
            if not path.is_file() or path.suffix.lower().lstrip(".") not in TABULAR:
                continue
            try:
                if not path.resolve().is_relative_to(root.resolve()):
                    raise ValueError("File outside dataset directory")
                with path.open("rb") as stream:
                    result = import_csv(db, owner, path.name, stream.read(MAX_BYTES + 1), category)
                imported.append({"file": str(path.relative_to(root)), "category": category, "records_ok": result.records_ok, "records_failed": result.records_failed})
            except ValueError as exc:
                db.rollback()
                message = str(exc)
                if "Duplicate import" in message:
                    skipped.append({"file": str(path.relative_to(root)), "reason": message})
                else:
                    errors.append({"file": str(path.relative_to(root)), "error": message})
    return {"root": str(root), "imported": imported, "skipped": skipped, "errors": errors}

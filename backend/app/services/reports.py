import csv, io
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import BankTransaction, Anomaly

def csv_report(db: Session, company_id: int, report_type="reconciliation"):
    if report_type not in {"reconciliation", "anomalies"}:
        raise ValueError(f"Unsupported report type: {report_type}")
    out = io.StringIO(); writer = csv.writer(out)
    if report_type == "anomalies":
        writer.writerow(["id", "type", "severity", "entity_id", "amount", "explanation"])
        for x in db.scalars(select(Anomaly).where(Anomaly.company_id == company_id)).all(): writer.writerow([x.id, x.anomaly_type, x.severity, x.entity_id, x.amount, x.explanation])
    else:
        writer.writerow(["id", "date", "reference", "description", "amount", "currency", "status"])
        for x in db.scalars(select(BankTransaction).where(BankTransaction.company_id == company_id)).all(): writer.writerow([x.id, x.transaction_date, x.reference, x.description, x.amount, x.currency, x.status])
    return out.getvalue().encode()


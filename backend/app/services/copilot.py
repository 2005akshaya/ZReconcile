from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Anomaly, BankTransaction, ClientInvoice, VendorInvoice


def _result(text: str):
    return {"answer": text, "provider": "database", "grounded": True,
            "generated_at": datetime.now(timezone.utc).isoformat()}


def answer(db: Session, company_id: int, question: str):
    """Answer from current ledger rows; never substitute a canned answer for an unknown intent."""
    q = " ".join(question.lower().split())
    unmatched_value = db.scalar(select(func.coalesce(func.sum(BankTransaction.amount), 0)).where(BankTransaction.company_id == company_id, BankTransaction.status == "unmatched")) or 0
    unmatched_count = db.scalar(select(func.count(BankTransaction.id)).where(BankTransaction.company_id == company_id, BankTransaction.status == "unmatched")) or 0
    total = db.scalar(select(func.count(BankTransaction.id)).where(BankTransaction.company_id == company_id)) or 0
    matched_count = db.scalar(select(func.count(BankTransaction.id)).where(BankTransaction.company_id == company_id, BankTransaction.status == "matched")) or 0
    pending = db.scalar(select(func.count(ClientInvoice.id)).where(ClientInvoice.company_id == company_id, ClientInvoice.status == "pending")) or 0
    anomalies = db.scalar(select(func.count(Anomaly.id)).where(Anomaly.company_id == company_id, Anomaly.status == "open")) or 0

    if ("vendor" in q or "supplier" in q) and ("unmatch" in q or "discrep" in q):
        text = ("I can’t rank unmatched bank transactions by vendor from the current schema: bank transactions "
                "contain a description, but no vendor identifier. I won’t infer a vendor from free text. "
                "Upload or map vendor IDs to the bank data first.")
    elif ("vendor" in q or "supplier" in q) and ("pending" in q or "invoice" in q):
        rows = db.execute(select(VendorInvoice.vendor_name, func.count(VendorInvoice.id), func.sum(VendorInvoice.amount))
                          .where(VendorInvoice.company_id == company_id, VendorInvoice.status == "pending")
                          .group_by(VendorInvoice.vendor_name).order_by(func.sum(VendorInvoice.amount).desc()).limit(5)).all()
        if rows:
            items = "; ".join(f"{name}: {count} invoices, ₹{amount:,.2f}" for name, count, amount in rows)
            text = f"Top vendors by pending invoice value: {items}."
        else:
            text = "There are no pending vendor invoices in the current database."
    elif "rate" in q and ("reconcil" in q or "match" in q):
        rate = round(matched_count / total * 100, 2) if total else 0
        text = f"The current reconciliation rate is {rate:.2f}% ({matched_count} matched of {total} bank transactions)."
    elif "why" in q and "unmatch" in q:
        row = db.scalar(select(BankTransaction).where(BankTransaction.company_id == company_id, BankTransaction.status == "unmatched").order_by(BankTransaction.amount.desc()))
        text = f"{row.description} is unmatched because no invoice met the configured reference, amount, date, and party similarity thresholds." if row else "There are no unmatched transactions."
    elif "duplicate" in q:
        rows = db.scalars(select(Anomaly).where(Anomaly.company_id == company_id, Anomaly.anomaly_type == "duplicate_payment", Anomaly.status == "open").limit(10)).all()
        text = "Duplicate payment records: " + (", ".join(f"transaction {row.entity_id} (₹{row.amount:,.2f})" for row in rows) if rows else "none found") + "."
    elif "unmatched" in q:
        text = f"There are {unmatched_count} unmatched transactions totaling ₹{unmatched_value:,.2f}."
    elif "outstanding" in q or "pending" in q:
        text = f"{pending} client invoices are pending reconciliation and may require collection or review."
    elif "summar" in q and ("month" in q or "discrep" in q):
        text = f"This period has {unmatched_count} unmatched transactions, {anomalies} open anomalies, and {pending} pending invoices."
    elif "anomal" in q:
        text = f"There are {anomalies} open anomalies. Review duplicate-payment and unmatched-transaction records first."
    else:
        text = ("I can answer questions about unmatched transactions, reconciliation rate, pending invoices, "
                "duplicate payments, and open anomalies. I don’t have enough structured data to answer that question accurately.")
    return _result(text)

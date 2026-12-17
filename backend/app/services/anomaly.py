from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import BankTransaction, ClientInvoice, Anomaly, ReconciliationRule

def detect(db: Session, company_id: int):
    found = []
    existing = {(x.anomaly_type, x.entity_type, x.entity_id) for x in db.scalars(select(Anomaly).where(Anomaly.company_id == company_id, Anomaly.status == "open")).all()}
    txs = db.scalars(select(BankTransaction).where(BankTransaction.company_id == company_id)).all()
    groups = defaultdict(list)
    for tx in txs: groups[(str(tx.amount), tx.transaction_date, tx.description.lower())].append(tx)
    for _, rows in groups.items():
        if len(rows) > 1:
            for tx in rows:
                key = ("duplicate_payment", "bank_transaction", tx.id)
                if key not in existing: found.append(Anomaly(company_id=company_id, anomaly_type=key[0], severity="high", entity_type=key[1], entity_id=tx.id, amount=tx.amount, explanation="Same amount, date, and description occur more than once."))
    # Repeated activity in a short window is suspicious even when amounts differ.
    by_party = defaultdict(list)
    for tx in txs:
        party = tx.description.lower().split(" payment", 1)[0].strip()
        by_party[party].append(tx)
    for party, rows in by_party.items():
        if party and len(rows) >= 4:
            rows.sort(key=lambda row: row.transaction_date)
            for left, right in zip(rows, rows[1:]):
                if (right.transaction_date - left.transaction_date).days <= 1:
                    key = ("unexpected_frequency", "bank_transaction", right.id)
                    if key not in existing:
                        found.append(Anomaly(company_id=company_id, anomaly_type=key[0], severity="medium", entity_type=key[1], entity_id=right.id, amount=right.amount, explanation=f"{party} has {len(rows)} transactions with multiple payments within one day."))
                    break
    for tx in txs:
        if tx.status == "unmatched" and ("unmatched_transaction", "bank_transaction", tx.id) not in existing: found.append(Anomaly(company_id=company_id, anomaly_type="unmatched_transaction", severity="medium", entity_type="bank_transaction", entity_id=tx.id, amount=tx.amount, explanation="No sufficiently reliable invoice match was found."))
        if tx.amount >= 500000 and ("unusual_amount", "bank_transaction", tx.id) not in existing: found.append(Anomaly(company_id=company_id, anomaly_type="unusual_amount", severity="high", entity_type="bank_transaction", entity_id=tx.id, amount=tx.amount, explanation="Amount exceeds the deterministic high-value threshold."))
    invoices = db.scalars(select(ClientInvoice).where(ClientInvoice.company_id == company_id)).all()
    # Optional rule: flag transactions older than a configured age.
    age_rules = db.scalars(select(ReconciliationRule).where(ReconciliationRule.company_id == company_id, ReconciliationRule.enabled.is_(True), ReconciliationRule.rule_type.in_(["aged_transaction", "transaction_age"]))).all()
    for rule in age_rules:
        days = int(rule.config.get("days", 30))
        cutoff = date.today() - timedelta(days=days)
        for tx in txs:
            key = ("aged_transaction", "bank_transaction", tx.id)
            if tx.transaction_date < cutoff and tx.status in {"unmatched", "review"} and key not in existing:
                found.append(Anomaly(company_id=company_id, anomaly_type=key[0], severity="medium", entity_type=key[1], entity_id=tx.id, amount=tx.amount, explanation=f"Transaction is older than the configured {days}-day review window."))
    for inv in invoices:
        if inv.due_date < __import__('datetime').date.today() and inv.status == "pending" and ("overdue_invoice", "client_invoice", inv.id) not in existing: found.append(Anomaly(company_id=company_id, anomaly_type="overdue_invoice", severity="medium", entity_type="client_invoice", entity_id=inv.id, amount=inv.amount, explanation="Invoice due date has passed and it remains pending."))
    db.add_all(found); db.flush(); return found


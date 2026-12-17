from datetime import date
from decimal import Decimal
import re
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import BankTransaction, ClientInvoice, Match, ReconciliationRule
from app.services.currency import convert_to_inr

def similarity(a: str, b: str) -> float:
    tokens_a, tokens_b = set(re.findall(r"[a-z0-9]+", a.lower())), set(re.findall(r"[a-z0-9]+", b.lower()))
    if tokens_a & tokens_b: return 80
    a, b = re.sub(r"[^a-z0-9]", "", a.lower()), re.sub(r"[^a-z0-9]", "", b.lower())
    if not a or not b: return 0
    if a in b or b in a: return 100
    from difflib import SequenceMatcher
    return round(SequenceMatcher(None, a, b).ratio() * 100, 2)

def _invoice_ref(text, invoice_number):
    return invoice_number.lower() in text.lower().replace(" ", "")

def score_match(tx, inv, amount_tolerance=Decimal("10"), date_tolerance=3, transaction_amount=None, invoice_amount=None):
    reasons, rules, score = [], [], Decimal("0")
    if _invoice_ref(tx.description + " " + (tx.reference or ""), inv.invoice_number): score += 55; reasons.append("exact invoice reference"); rules.append("exact_invoice_reference")
    delta = abs(Decimal(transaction_amount if transaction_amount is not None else tx.amount) - Decimal(invoice_amount if invoice_amount is not None else inv.amount))
    if delta == 0: score += 25; reasons.append("exact amount"); rules.append("exact_amount")
    elif delta <= amount_tolerance: score += 18; reasons.append(f"amount within tolerance ({delta})"); rules.append("amount_tolerance")
    else: reasons.append(f"amount mismatch ({delta})")
    days = abs((tx.transaction_date - inv.invoice_date).days)
    if days == 0: score += 10; reasons.append("same date"); rules.append("exact_date")
    elif days <= date_tolerance: score += 7; reasons.append(f"date within {date_tolerance} days"); rules.append("date_tolerance")
    name_score = similarity(tx.description, inv.client_name)
    if name_score >= 60: score += 20; reasons.append("similar client/description"); rules.append("fuzzy_party")
    category = "matched" if score >= 80 else "potential" if score >= 35 else "unmatched"
    return min(score, Decimal("100")), category, "; ".join(reasons) or "no reliable matching signals", rules

def reconcile(db: Session, company_id: int, amount_tolerance=Decimal("10"), date_tolerance=3):
    # A run is a reproducible snapshot: replace prior suggestions and statuses
    # while preserving approved/rejected decisions for auditability.
    existing = db.scalars(select(Match).join(BankTransaction, Match.transaction_id == BankTransaction.id).where(BankTransaction.company_id == company_id, Match.status == "suggested")).all()
    for item in existing:
        db.delete(item)
    txs = db.scalars(select(BankTransaction).where(BankTransaction.company_id == company_id)).all()
    invs = db.scalars(select(ClientInvoice).where(ClientInvoice.company_id == company_id)).all()
    decisions = db.scalars(
        select(Match)
        .join(BankTransaction, Match.transaction_id == BankTransaction.id)
        .where(
            BankTransaction.company_id == company_id,
            Match.status.in_(["approved", "rejected", "manual_review"]),
        )
        .order_by(Match.id.desc())
    ).all()
    decisions_by_transaction = {}
    for match in decisions:
        decisions_by_transaction.setdefault(match.transaction_id, match)
    configured_rules = db.scalars(select(ReconciliationRule).where(ReconciliationRule.company_id == company_id, ReconciliationRule.enabled.is_(True)).order_by(ReconciliationRule.priority)).all()
    for rule in configured_rules:
        if rule.rule_type == "amount_tolerance": amount_tolerance = Decimal(str(rule.config.get("amount", amount_tolerance)))
        if rule.rule_type == "date_tolerance": date_tolerance = int(rule.config.get("days", date_tolerance))
    results = []
    reserved_invoices = set()
    for tx in txs:
        decision = decisions_by_transaction.get(tx.id)
        if decision:
            tx.status = {
                "approved": "matched",
                "rejected": "unmatched",
                "manual_review": "review",
            }[decision.status]
            results.append(decision)
            if decision.status == "approved" and decision.invoice_id:
                reserved_invoices.add(decision.invoice_id)
            continue
        candidates = []
        for inv in invs:
            if inv.id in reserved_invoices: continue
            tx_amount, inv_amount = tx.amount, inv.amount
            if tx.currency != inv.currency:
                tx_amount, _ = convert_to_inr(db, company_id, tx.amount, tx.currency, tx.transaction_date)
                inv_amount, _ = convert_to_inr(db, company_id, inv.amount, inv.currency, inv.invoice_date)
            candidates.append(score_match(tx, inv, amount_tolerance, date_tolerance, tx_amount, inv_amount) + (inv,))
        best = max(candidates, key=lambda x: x[0], default=(Decimal("0"), "unmatched", "no invoices", [], None))
        score, category, explanation, rule_ids, inv = best
        match = Match(transaction_id=tx.id, invoice_id=inv.id if inv else None, score=score, category=category, explanation=explanation, rule_ids=rule_ids)
        if inv and category == "matched": reserved_invoices.add(inv.id)
        db.add(match); tx.status = category; results.append(match)
    db.flush(); return results


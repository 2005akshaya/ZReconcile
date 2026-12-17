from datetime import date, datetime, timedelta
from decimal import Decimal
from app.models import Company, BankTransaction, ClientInvoice, ExchangeRate, Schedule
from app.services.matching import score_match
from app.services.anomaly import detect
from app.services.currency import convert_to_inr
from app.services.ocr import extract_invoice_fields
from app.services.realtime import _schedule_due

def test_exact_invoice_matching():
    tx = BankTransaction(transaction_date=date(2026, 12, 12), description="TCS PAYMENT INV-1024", amount=Decimal("50000"), currency="INR")
    inv = ClientInvoice(invoice_number="INV-1024", client_name="TCS", invoice_date=date(2026, 12, 12), due_date=date(2027, 1, 11), amount=Decimal("50000"))
    score, category, explanation, rules = score_match(tx, inv)
    assert score == 100 and category == "matched" and "exact_invoice_reference" in rules

def test_tolerance_and_unmatched():
    tx = BankTransaction(transaction_date=date(2026, 12, 12), description="Acme payment", amount=Decimal("10005"), currency="INR")
    inv = ClientInvoice(invoice_number="INV-1", client_name="Acme", invoice_date=date(2026, 12, 14), due_date=date(2027, 1, 14), amount=Decimal("10000"))
    score, category, _, _ = score_match(tx, inv, Decimal("10"), 3)
    assert category == "potential" and score >= 45

def test_fx_conversion(db):
    company = Company(name="Test"); db.add(company); db.flush(); db.add(ExchangeRate(company_id=company.id, currency="USD", effective_date=date(2026, 12, 1), rate_to_inr=Decimal("84"))); db.commit()
    converted, rate = convert_to_inr(db, company.id, Decimal("10"), "USD", date(2026, 12, 2))
    assert converted == Decimal("840.00") and rate == Decimal("84")

def test_duplicate_anomaly(db):
    company = Company(name="Test"); db.add(company); db.flush()
    for _ in range(2): db.add(BankTransaction(company_id=company.id, transaction_date=date.today(), description="same", amount=Decimal("100"), status="unmatched"))
    db.commit(); found = detect(db, company.id)
    assert any(x.anomaly_type == "duplicate_payment" for x in found)

def test_ocr_fallback():
    result = extract_invoice_fields("invoice.txt", b"Invoice Number: INV-99\nCurrency: USD\nTotal: 1,250.00")
    assert result["fields"]["invoice_number"] == "INV-99" and result["fields"]["total_amount"] == "1,250.00" and result["verified"] is False

def test_schedule_due_respects_frequency_and_enabled_state():
    now = datetime(2026, 12, 16, 12)
    schedule = Schedule(name="daily", frequency="daily", enabled=True)
    assert _schedule_due(schedule, now)
    schedule.last_run_at = now - timedelta(hours=23)
    assert not _schedule_due(schedule, now)
    schedule.last_run_at = now - timedelta(days=1)
    assert _schedule_due(schedule, now)
    schedule.frequency = "weekly"
    assert not _schedule_due(schedule, now)
    schedule.last_run_at = now - timedelta(days=7)
    assert _schedule_due(schedule, now)
    schedule.enabled = False
    assert not _schedule_due(schedule, now)


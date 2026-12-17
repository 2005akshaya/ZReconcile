from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.core.database import get_db
from app.models import BankTransaction, ClientInvoice, Company, Match

def test_health_and_dashboard(key):
    client = TestClient(app, headers={"Authorization": f"Bearer {key}"})
    assert client.get("/api/health").status_code == 200
    data = client.get("/api/dashboard").json()
    assert data["total_transactions"] > 0 and data["is_demo"] is False and "reconciliation_rate" in data
    assert isinstance(data["trend"], list)

def test_copilot_and_report(key):
    client = TestClient(app, headers={"Authorization": f"Bearer {key}"})
    answer = client.post("/api/copilot", json={"question": "What is our total unmatched transaction value?"})
    assert answer.status_code == 200 and answer.json()["grounded"] is True
    report = client.get("/api/reports/reconciliation.csv")
    assert report.status_code == 200 and "description" in report.text

def test_transaction_match_approval_and_realtime(db, key, monkeypatch):
    company = Company(name="Workflow test")
    db.add(company)
    db.flush()
    transaction = BankTransaction(
        company_id=company.id,
        transaction_date=date(2026, 12, 12),
        description="Acme payment INV-42",
        amount=125,
        currency="INR",
        status="potential",
    )
    invoice = ClientInvoice(
        company_id=company.id,
        invoice_number="INV-42",
        client_name="Acme",
        invoice_date=date(2026, 12, 12),
        due_date=date(2027, 1, 12),
        amount=125,
        currency="INR",
    )
    db.add_all([transaction, invoice])
    db.flush()
    match = Match(
        transaction_id=transaction.id,
        invoice_id=invoice.id,
        score=90,
        category="potential",
        explanation="Invoice reference and amount match.",
        rule_ids=["exact_invoice_reference", "exact_amount"],
    )
    db.add(match)
    db.commit()
    session_factory = sessionmaker(bind=db.get_bind(), expire_on_commit=False)

    def override_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    from app.manage import issue
    from app.services import realtime
    key = issue(db, "admin@example.test", company.id, "admin")
    monkeypatch.setattr(realtime, "SessionLocal", session_factory)
    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app, headers={"Authorization": f"Bearer {key}"}) as client:
            with client.websocket_connect("/api/ws") as socket:
                socket.send_text(key)
                assert socket.receive_json()["type"] == "connected"
                transaction_response = client.get("/api/transactions?limit=10")
                assert transaction_response.status_code == 200
                row = next(item for item in transaction_response.json() if item["id"] == transaction.id)
                assert row["match_id"] == match.id
                assert row["score"] == 90
                assert row["invoice"]["invoice_number"] == "INV-42"

                approval_response = client.post(
                    f"/api/matches/{match.id}/approval",
                    json={"action": "approve", "actor": "reviewer@example.test"},
                )
                assert approval_response.status_code == 200
                assert socket.receive_json() == {
                    "type": "approval_updated",
                    "match_id": match.id,
                    "action": "approve",
                }

                updated = next(
                    item
                    for item in client.get("/api/transactions?limit=10").json()
                    if item["id"] == transaction.id
                )
                assert updated["status"] == "matched"
                assert updated["match_status"] == "approved"
                rerun = client.post("/api/reconciliation/run")
                assert rerun.status_code == 200 and rerun.json()["matches"] == 1
                updated_after_rerun = next(
                    item
                    for item in client.get("/api/transactions?limit=10").json()
                    if item["id"] == transaction.id
                )
                assert updated_after_rerun["match_status"] == "approved"
                audit = client.get("/api/audit-logs").json()
                assert any(item["action"] == "approval_action" for item in audit)

                rate_response = client.post(
                    "/api/exchange-rates",
                    json={"currency": "USD", "effective_date": "2026-12-12", "rate_to_inr": "84.25"},
                )
                assert rate_response.status_code == 200
                assert rate_response.json()["rate_to_inr"] == 84.25

                extracted = client.post(
                    "/api/ocr/extract",
                    files={"file": ("invoice.txt", b"Invoice Number: INV-42\nTotal: 125.00", "text/plain")},
                )
                assert extracted.status_code == 200
                assert extracted.json()["fields"]["invoice_number"] == "INV-42"
                document_id = extracted.json()["id"]
                verified = client.post(
                    f"/api/ocr/{document_id}/verify",
                    json={"fields": extracted.json()["fields"], "verified": True},
                )
                assert verified.status_code == 200 and verified.json()["verified"] is True
                assert any(item["id"] == document_id for item in client.get("/api/ocr/documents").json())

                schedule = client.post(
                    "/api/automation",
                    json={"name": "Weekly review", "frequency": "weekly", "enabled": True},
                )
                assert schedule.status_code == 200
                scheduled_run = client.post(f"/api/automation/{schedule.json()['id']}/run")
                assert scheduled_run.status_code == 200
                assert scheduled_run.json()["status"] == "completed"
                updated_schedule = client.patch(
                    f"/api/automation/{schedule.json()['id']}",
                    json={"enabled": False},
                )
                assert updated_schedule.status_code == 200
                assert updated_schedule.json()["enabled"] is False
    finally:
        app.dependency_overrides.pop(get_db, None)


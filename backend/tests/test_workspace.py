from datetime import date
from fastapi.testclient import TestClient
from app.main import app
from app.manage import issue
from app.core.database import get_db
from app.models import Company, BankTransaction, ClientInvoice
from app.core import performance


def test_workspace_search_and_metrics(db, monkeypatch):
    from collections import OrderedDict
    monkeypatch.setattr(performance, "_windows", OrderedDict())
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    for owner in (1, 2):
        db.add(Company(name=str(owner)))
        db.flush()
        db.add(BankTransaction(company_id=owner, transaction_date=date.today(), description="Acme 10%", amount=20))
        db.add(ClientInvoice(company_id=owner, client_name="Acme", invoice_number="INV-44",
                             invoice_date=date.today(), due_date=date.today(), amount=20))
    db.commit()
    def client(email, owner, role):
        return TestClient(app, headers={"Authorization": "Bearer " + issue(db, email, owner, role)})
    a = client("a@example.test", 1, "admin")
    b = client("b@example.test", 2, "admin")
    v = client("v@example.test", 1, "viewer")
    for endpoint in ("transactions", "invoices"):
        rows = a.get("/api/" + endpoint, params={"q":"acme"}).json()
        assert [row["company_id"] for row in rows] == [1]
    assert a.get("/api/invoices", params={"q":"%"}).json() == []
    assert a.get("/api/performance").json()["requests"] == 3
    assert b.get("/api/performance").json()["requests"] == 0
    assert v.get("/api/performance").status_code == 403


def test_import_category_before_paging(db, monkeypatch):
    from app.models import SourceFile
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    db.add_all([Company(name="A"), Company(name="B")])
    db.flush()
    token = issue(db, "imports@example.test", 1, "admin")
    for i, (owner, category) in enumerate([(1, "payroll"), (1, "payroll"),
                                           (1, "bank_statements"), (2, "payroll")]):
        db.add(SourceFile(company_id=owner, category=category, filename=f"{i}.csv", sha256=f"{i:064x}"))
    db.commit()
    client = TestClient(app, headers={"Authorization": "Bearer " + token})
    first = client.get("/api/imports?category=payroll&limit=1")
    assert first.headers["x-has-more"] == "true"
    assert [item["filename"] for item in first.json()] == ["1.csv"]
    last = client.get("/api/imports?category=payroll&limit=1&offset=1")
    assert last.headers["x-has-more"] == "false"
    assert [item["filename"] for item in last.json()] == ["0.csv"]
    assert len(client.get("/api/imports").json()) == 3

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.manage import issue
from app.core.database import get_db
from app.models import Company


@pytest.mark.parametrize("category,fields,values,term", [
    ("bank_statements", "description,reference", "Transfer,BANK-512", "bank-512"),
    ("client_invoices", "client_name,invoice_number", "Blue Co,C-123", "blue"),
    ("vendor_invoices", "vendor_name,invoice_number", "Acme,V-123", "v-123"),
    ("payroll", "employee_name", "Pat Kumar", "kumar"),
    ("saas_subscriptions", "vendor_name", "Mail System", "mail"),
    ("employee_expenses", "employee_name,description", "Pat,Taxi ride", "taxi"),
])
def test_category_records(db, monkeypatch, category, fields, values, term):
    db.add_all([Company(name="A"), Company(name="B")])
    db.commit()
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    def client(name, company, role):
        token = issue(db, name+"@example.test", company, role)
        return TestClient(app, client=(category + name, 1234), headers={"Authorization": "Bearer "+token})
    admin = client("first", 1, "admin")
    other = client("second", 2, "admin")
    viewer = client("viewer", 1, "viewer")
    csv = f"date,amount,currency,{fields}\n2026-01-01,42.10,INR,{values}\n2026-02-01,50,USD,{values}\n"
    result = admin.post("/api/imports", params={"category": category}, files={"file": ("data.csv", csv.encode(), "text/csv")})
    assert result.status_code == 200 and result.json()["records_ok"] == 2
    url = f"/api/imports/{category}/records"
    assert other.get(url).json() == []
    assert viewer.get(url).status_code == 403
    assert admin.get(url+"?limit=1").headers["x-has-more"] == "true"
    assert admin.get(url+"?limit=1&offset=1").json()[0]["currency"] == "INR"
    filters = dict(q=term, date_from="2026-01-01", date_to="2026-01-01", min_amount="42.10",
                   max_amount="42.10", currency="inr", limit=1)
    response = admin.get(url, params=filters)
    assert response.headers["x-has-more"] == "false"
    assert [x["amount"] for x in response.json()] == ["42.10"]
    assert admin.get(url, params={"q":"%"}).json() == []
    assert admin.get(url+"?min_amount=10&max_amount=0").status_code == 422
    assert admin.get(url+"?date_from=2026-02-01&date_to=2026-01-01").status_code == 422
    if category == "bank_statements":
        assert admin.get(url+"?status=matched").json() == []

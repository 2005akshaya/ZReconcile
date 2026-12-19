import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from starlette.websockets import WebSocketDisconnect
from app.main import app
from app.core.database import get_db
from app.core.database import SessionLocal
from app.manage import issue
from app.models import Company
from app.services import realtime


def test_legacy_upgrade_preserves_unassigned_rows(monkeypatch):
    from sqlalchemy import create_engine
    from app import manage
    engine = create_engine("sqlite://")
    monkeypatch.setattr(manage, "engine", engine)
    monkeypatch.setattr(manage, "SessionLocal", sessionmaker(bind=engine))
    with engine.begin() as conn:
        for table in ("audit_logs", "extracted_documents"):
            conn.exec_driver_sql(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, created_at TIMESTAMP)")
            conn.exec_driver_sql(f"INSERT INTO {table} (id) VALUES (1)")
    manage.upgrade()
    manage.upgrade()
    with engine.connect() as conn:
        for table in ("audit_logs", "extracted_documents"):
            assert conn.exec_driver_sql(f"SELECT id, company_id FROM {table}").all() == [(1, None)]


def auth(token):
    return {"Authorization": "Bearer " + token}


def test_anonymous_and_origin_controls(key):
    client = TestClient(app)
    for path, methods in app.openapi()["paths"].items():
        if path in {"/api/health", "/api/auth/login", "/api/auth/signup"}:
            continue
        for method in methods:
            assert client.request(method, path).status_code == 401, path
    for origin, expected in [("https://invalid.example", 400), ("http://localhost:5173", 200)]:
        response = client.options("/api/me", headers={"Origin": origin,
            "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"})
        assert response.status_code == expected
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/ws", headers={"Origin": "https://invalid.example"}):
            pytest.fail("Unexpected origin accepted")
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/ws") as socket:
            socket.send_text("invalid")
            socket.receive_json()


def test_admin_can_update_own_access_key():
    with SessionLocal() as session:
        token = issue(session, "rotate@example.test", 1, "admin")
    client = TestClient(app, headers=auth(token))
    replacement = "admin-self-managed-key-2026"
    response = client.post("/api/auth/access-key", json={"access_key": replacement})
    assert response.status_code == 200 and response.json() == {"updated": True}
    assert client.get("/api/me").status_code == 401
    replacement_client = TestClient(app, headers=auth(replacement))
    assert replacement_client.get("/api/me").json()["role"] == "admin"


def test_two_companies_and_roles(db, monkeypatch):
    db.add_all([Company(name="A"), Company(name="B")])
    db.commit()
    factory = sessionmaker(bind=db.get_bind(), expire_on_commit=False)
    def session():
        with factory() as conn:
            yield conn
    monkeypatch.setitem(app.dependency_overrides, get_db, session)
    monkeypatch.setattr(realtime, "SessionLocal", factory)
    a = TestClient(app, headers=auth(issue(db, "a@example.test", 1, "admin")))
    b = TestClient(app, headers=auth(issue(db, "b@example.test", 2, "admin")))
    view = TestClient(app, headers=auth(issue(db, "v@example.test", 1, "viewer")))
    review = TestClient(app, headers=auth(issue(db, "r@example.test", 1, "reviewer")))
    assert view.post("/api/reconciliation/run").status_code == 403
    assert review.post("/api/rules", json={}).status_code == 403
    assert b.post("/api/datasets/ingest").status_code == 403
    assert [c["name"] for c in a.get("/api/companies").json()] == ["A"]
    doc = a.post("/api/ocr/extract", files={"file": ("test.txt", b"Total: 10")}).json()
    verify = f"/api/ocr/{doc['id']}/verify"
    assert b.post(verify, json={}).status_code == 404
    assert view.post(verify, json={}).status_code == 403
    assert review.post(verify, json={}).status_code == 200
    assert b.get("/api/ocr/documents").json() == []
    assert b.get("/api/audit-logs").json() == []
    assert {x["actor"] for x in a.get("/api/audit-logs").json()} == {"a@example.test", "r@example.test"}
    file = {"file": ("bank.csv", b"date,amount,description\n2026-01-01,10,Sample")}
    url = "/api/imports?category=bank_statements"
    assert a.post(url, files=file).status_code == 200
    assert a.post(url, files=file).status_code == 400
    assert a.post("/api/reconciliation/run").status_code == 200
    assert b.get("/api/dashboard").json()["pending_approvals"] == 0
    match = a.get("/api/matches").json()[0]
    action = f"/api/matches/{match['id']}/approval"
    assert b.post(action, json={"action":"reject"}).status_code == 404
    assert review.post(action, json={"action":"reject","actor":"fake"}).status_code == 200
    assert b.get("/api/approvals").json() == []
    assert a.get("/api/approvals").json()[0]["actor"] == "r@example.test"
    assert b.post(url, files=file).status_code == 200
    issue(db, "v@example.test", 1, "viewer")
    assert view.get("/api/me").status_code == 401

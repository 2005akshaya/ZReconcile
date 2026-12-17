from datetime import date
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from app.main import app
from app.core.database import get_db
from app.models import Anomaly, BankTransaction, Match, Company, Schedule
from app.manage import issue
from app import manage


def test_page_bounds_and_filters(db, monkeypatch):
    db.add(Company(name="Paging"))
    db.flush()
    token = issue(db, "paging@example.test", 1, "admin")
    for i in range(5):
        db.add(BankTransaction(company_id=1, transaction_date=date.today(),
            description=str(i), amount=1, status="review" if i == 0 else "unmatched"))
    db.flush()
    db.add(Match(transaction_id=1, score=1, category="unmatched", explanation="test"))
    for i in range(7):
        db.add(Anomaly(company_id=1, entity_type="bank_transaction", entity_id=1,
                       anomaly_type="test", explanation="fixture", severity="medium",
                       status="open" if i < 6 else "closed"))
    db.commit()
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)
    c = TestClient(app, headers={"Authorization": "Bearer " + token})
    assert c.get("/api/dashboard").json()["open_anomalies"] == 6
    sample = c.get("/api/anomalies?limit=5&open_only=true").json()
    assert len(sample) == 5 and all(x["status"] == "open" for x in sample)
    url = "/api/transactions?limit=2"
    first = c.get(url)
    assert first.headers["x-has-more"] == "true"
    assert [row["id"] for row in first.json()] == [5, 4]
    assert [row["id"] for row in c.get(url+"&offset=2").json()] == [3, 2]
    assert c.get(url+"&offset=4").headers["x-has-more"] == "false"
    for query in ("pending=true", "status=review"):
        assert c.get(url+"&"+query).json()[0]["id"] == 1
    for query in ("limit=-1","limit=501","offset=-1","status=invalid"):
        assert c.get("/api/transactions?"+query).status_code == 422
    for config in ({"days":-1}, {"days":1.5}, {"amount":1}):
        assert c.post("/api/rules", json={"rule_type":"date_tolerance","name":"age","config":config}).status_code == 422
    assert c.post("/api/automation", json={"frequency":"daily","name":" "}).status_code == 422
    assert c.post("/api/matches/1/approval", json={"action":"reject"}).status_code == 200
    assert c.post("/api/matches/1/approval", json={"action":"approve"}).status_code == 409


def test_readiness_and_domain(monkeypatch, tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.core import database
    engine = create_engine("sqlite:///" + str(tmp_path / "ready.db"))
    factory = sessionmaker(bind=engine)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(manage, "engine", engine)
    monkeypatch.setattr(manage, "SessionLocal", factory)
    with TestClient(app) as client:
        assert client.get("/api/health?ready=true").status_code == 503
        manage.upgrade()
        assert client.get("/api/health?ready=true").status_code == 200
        with pytest.raises(IntegrityError), factory.begin() as session:
            session.add(Schedule(company_id=1, name="invalid", frequency="never"))
    engine.dispose()

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import date
import os
import pytest
from sqlalchemy import create_engine, select, func, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
from fastapi.testclient import TestClient
from app.main import app
from app import manage
from app.models import Schedule, ReconciliationRun, BankTransaction, Company
from app.services import scheduler, uploads
from app.core.guard import Window


def test_uploads(key, monkeypatch):
    c = TestClient(app, headers={"Authorization": "Bearer " + key})
    url = "/api/imports?category=bank_statements"
    for name, data, mime in [
        ("bad.csv", b"date,amount\n2026-01-01,5", "image/png"),
        ("bad.csv", b"junk", "text/csv"),
        ("bad.json", b"123", "application/json"),
        ("bad.xlsx", b"bad", "application/octet-stream"),
        ("bad.csv", b"date,amount\n2026-01-01,NaN", "text/csv"),
    ]:
        assert c.post(url, files={"file": (name, data, mime)}).status_code == 400
    for data in (b"", b"not a pdf", b"%PDF-broken"):
        assert c.post("/api/ocr/extract", files={"file": ("bad.pdf", data, "application/pdf")}).status_code == 400
    monkeypatch.setattr(uploads, "MAX_BYTES", 8)
    for path in (url, "/api/ocr/extract"):
        assert c.post(path, files={"file": ("a.txt", b"x"*9)}).status_code == 413
    assert c.post("/api/ocr/extract", files={"file": ("a.txt", b"Total: 1")}).status_code == 200


def test_limits_and_safe_logs(caplog):
    import logging
    caplog.set_level(logging.INFO, logger="uvicorn.error.security")
    w = Window()
    assert w.allow("a", 1, lambda: 1)
    assert not w.allow("a", 1, lambda: 2)
    assert w.allow("b", 1, lambda: 2)
    assert w.allow("a", 1, lambda: 61)
    c = TestClient(app, client=("limit-test", 123))
    assert c.post("/api/imports", headers={"Content-Length": "999999999"}).status_code == 413
    for _ in range(60):
        result = c.post("/api/copilot", headers={"Authorization": "Bearer private-sentinel"})
    assert result.status_code == 429
    assert "api_access" in caplog.text and "private-sentinel" not in caplog.text


def test_valid_files(key):
    import io
    import pymupdf
    from openpyxl import Workbook
    c = TestClient(app, headers={"Authorization": "Bearer " + key})
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((72, 72), "Invoice Number: INV-987")
        result = c.post("/api/ocr/extract", files={"file": ("invoice.pdf", pdf.tobytes(), "application/pdf")})
        assert result.json()["fields"]["invoice_number"] == "INV-987"
    workbook = Workbook()
    workbook.active.append(["date", "amount"])
    workbook.active.append(["2026-01-01", 10])
    stream = io.BytesIO()
    workbook.save(stream)
    for name, data in [("data.xlsx", stream.getvalue()), ("data.json", b'[{"date":"2026-01-01","amount":10}]')]:
        result = c.post("/api/imports?category=bank_statements", files={"file": (name, data)})
        assert result.status_code == 200 and result.json()["records_ok"] == 1


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    engine = create_engine("sqlite:///" + str(tmp_path / "jobs.db"))
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(manage, "engine", engine)
    monkeypatch.setattr(manage, "SessionLocal", factory)
    manage.upgrade()
    manage.upgrade()
    with factory.begin() as db:
        db.add(Schedule(company_id=1, name="test", frequency="daily"))
    yield factory
    engine.dispose()


def test_atomic_schedule(isolated):
    barrier = Barrier(2)
    def worker(_):
        with isolated() as db:
            job = db.get(Schedule, 1)
            barrier.wait(timeout=10)
            return scheduler.run_schedule(db, job, automatic=True) is not None
    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(worker, range(2))) == 1
    with isolated() as db:
        assert db.scalar(select(func.count(ReconciliationRun.id))) == 1
        assert db.scalar(text("SELECT COUNT(*) FROM schema_revisions")) == len(manage.REVISIONS)
        for table in ("extracted_documents", "audit_logs"):
            with pytest.raises(IntegrityError, match="Missing company ownership"):
                db.execute(text(f"INSERT INTO {table} (company_id) VALUES (NULL)"))
            db.rollback()


def test_schedule_failure(isolated, monkeypatch):
    def fail(db, owner):
        db.add(BankTransaction(company_id=owner, transaction_date=date.today(), amount=1, description="test"))
        db.flush()
        raise ValueError("test")
    monkeypatch.setattr(scheduler, "reconcile", fail)
    with isolated() as db, pytest.raises(ValueError):
        scheduler.run_schedule(db, db.get(Schedule, 1))
    with isolated() as db:
        assert db.scalar(select(BankTransaction)) is None
        assert db.get(Schedule, 1).last_status == "failed"
        assert db.scalar(select(ReconciliationRun.status)) == "failed"


def test_postgresql_schema(monkeypatch):
    url = os.getenv("ZRECONCILE_TEST_POSTGRES")
    if not url:
        pytest.skip("No disposable PostgreSQL test URL")
    import uuid
    schema = "test_" + uuid.uuid4().hex
    engine = create_engine(url, hide_parameters=True)
    assert engine.dialect.name == "postgresql"
    with engine.connect() as connection:
        with connection.begin() as transaction:
            connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
            connection.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
            from contextlib import nullcontext
            from types import SimpleNamespace
            monkeypatch.setattr(manage, "engine", SimpleNamespace(begin=lambda: nullcontext(connection)))
            factory = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")
            monkeypatch.setattr(manage, "SessionLocal", factory)
            manage.upgrade()
            manage.upgrade()
            with factory() as db:
                assert db.scalar(select(Company.id)) == 1
                assert db.scalar(text("SELECT COUNT(*) FROM schema_revisions")) == len(manage.REVISIONS)
            transaction.rollback()
    engine.dispose()

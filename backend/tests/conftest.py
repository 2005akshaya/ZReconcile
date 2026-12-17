import os
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["ZRECONCILE_ENV"] = "test"
os.environ["GEMINI_API_KEY"] = ""
os.environ.pop("ZRECONCILE_DATASET_COMPANY", None)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base
import pytest
from app.core.database import engine, SessionLocal
from app.models import Company
from app.manage import issue
from app.services.dataset_ingest import ingest_dataset_folder

@pytest.fixture(scope="session")
def key():
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        session.add(Company(name="Test workspace"))
        session.commit()
        token = issue(session, "admin@example.test", 1, "admin")
        ingest_dataset_folder(session)
        return token

@pytest.fixture
def db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session(); yield session; session.close()


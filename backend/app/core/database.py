from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from .config import DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
pool = StaticPool if DATABASE_URL in {"sqlite://", "sqlite:///:memory:"} else None
engine_kwargs = {"connect_args": connect_args, "future": True}
if pool: engine_kwargs["poolclass"] = pool
engine = create_engine(DATABASE_URL, pool_pre_ping=True, hide_parameters=True, **engine_kwargs)
if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def enable_integrity(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=15000")
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


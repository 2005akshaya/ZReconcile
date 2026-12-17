"""Loopback-only isolated application for Playwright."""
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import uvicorn

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    with TemporaryDirectory() as directory:
        os.environ.update(DATABASE_URL="sqlite:///" + directory + "/test.db", ZRECONCILE_ENV="test",
                          ZRECONCILE_ORIGINS="http://127.0.0.1:5187", GEMINI_API_KEY="")
        from app.main import app
        from app.manage import upgrade, SessionLocal, digest
        from app.models import BankTransaction, AccessKey, User
        upgrade()
        with SessionLocal.begin() as db:
            user = User(email="browser@example.test", role="admin", company_id=1)
            db.add(user)
            db.flush()
            db.add(AccessKey(user_id=user.id, digest=digest("browser-only"), expires_at=datetime.utcnow()+timedelta(hours=1)))
            for i in range(51):
                db.add(BankTransaction(company_id=1, transaction_date=date.today(), amount=10,
                    description=f"Payment {i}", status="review" if i == 0 else "unmatched"))
        uvicorn.run(app, host="127.0.0.1", port=8197, lifespan="off")

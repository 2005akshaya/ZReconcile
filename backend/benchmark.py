"""Run from backend in a fresh interpreter. No live credentials or dataset access."""
if __name__ == "__main__":
    import os
    import argparse
    from datetime import date
    from time import perf_counter
    from statistics import median
    from math import ceil

    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=1000)
    parser.add_argument("--samples", type=int, default=20)
    args = parser.parse_args()
    if not 1 <= args.rows <= 100000 or not 1 <= args.samples <= 90:
        parser.error("Use 1–100000 rows and 1–90 samples")
    os.environ.update(DATABASE_URL="sqlite:///:memory:", ZRECONCILE_ENV="benchmark", GEMINI_API_KEY="")
    from app.main import app
    from app.manage import SessionLocal, upgrade, issue
    from app.models import BankTransaction
    from fastapi.testclient import TestClient

    upgrade()
    with SessionLocal() as db:
        key = issue(db, "bench@example.test", 1, "admin")
        db.bulk_insert_mappings(BankTransaction, [
            dict(company_id=1, transaction_date=date.today(), description=f"Payment {i}", amount=10)
            for i in range(args.rows)])
        db.commit()
    client = TestClient(app, headers={"Authorization": "Bearer " + key})
    print(f"Local TestClient, SQLite in memory, {args.rows} rows, {args.samples} samples per endpoint")
    for path in ("/api/dashboard", "/api/transactions?limit=50", "/api/transactions?q=Payment%209"):
        client.get(path).raise_for_status()
        times = []
        for _ in range(args.samples):
            start = perf_counter()
            client.get(path).raise_for_status()
            times.append((perf_counter() - start) * 1000)
        print(f"{path} median {median(times):.2f} ms, p95 {sorted(times)[ceil(len(times)*.95)-1]:.2f} ms")

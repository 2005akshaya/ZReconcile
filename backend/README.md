# Z-Reconcile backend

FastAPI + SQLAlchemy backend for the Z-Reconcile reconciliation platform.

## Run

```powershell
cd backend
python -m pip install -r requirements.txt
python -m app.manage upgrade
python -m app.manage issue admin@example.test 1 admin
uvicorn app.main:app --reload
```

Back up the database before upgrading. Use the company ID printed by upgrade and your own email. See the [operator instructions](../README.md) for roles, key handling, legacy records and dataset ownership. The default database is `backend/zreconcile.db`.

Optional Gemini explanations require `GEMINI_API_KEY`; without it, `/api/copilot` uses deterministic database-grounded answers. OCR uses PyMuPDF for text PDFs and returns an unverified draft. APScheduler, RapidFuzz, and OpenPyXL have safe runtime fallbacks when not installed.

## Tests

Run the suite with the project environment. Tests use disposable SQLite databases. To include PostgreSQL set ZRECONCILE_TEST_POSTGRES to a dedicated postgresql+psycopg connection URL with permission to create a schema. The test uses a unique schema and rolls the transaction back. Never set this to the live database.

```powershell
python -m pytest -q
```

## Production rollout

1. Stop every API process, back up the database and verify the backup restores into an isolated instance. Keep the previous release for rollback.
2. Install requirements. Set ZRECONCILE_ENV=production and supply DATABASE_URL through a secret manager. Use PostgreSQL with psycopg, certificate verification for remote connections and a restricted runtime account. Set ZRECONCILE_ORIGINS explicitly. Production mode refuses SQLite.
3. Run `python -m app.manage upgrade` once using a schema owner. This tracks forward revisions in schema_revisions. It creates a fresh schema or upgrades the selected database in place. It does **not** copy an existing SQLite ledger to PostgreSQL. For a populated workspace, plan and validate a separate offline transfer including keys, foreign keys, sequences, counts and financial totals before cutover. Do not point an empty production database at an existing dataset folder as a substitute for transfer.
4. Confirm company ownership, assign the watched folder to its company and issue access keys as needed. Keep any unassigned historical OCR and audit records quarantined pending ownership review. Restart using the restricted runtime account. Verify sign-in, report totals, review permissions and scheduler history. Restore the backup with the previous release if validation fails.

## Operational limits

Upgrade to revision 3 before deploying the paginated client. This adds query indexes and validates status transitions at write time for the supported status values. Review existing invalid data separately. GET collections for transactions, invoices, matches, approvals, anomalies, imports, extracted documents, rules, audit events, schedules and exchange rates accept limit (1–500, default 100) and offset (default 0). Read X-Has-More before fetching the next page. Transactions support status and pending=true filters. CSV exports still include the full workspace.

Monitor GET /api/health for process liveness and GET /api/health?ready=true for database connectivity, migration history and running worker tasks. A 503 indicates that readiness failed. Inspect duration_ms and status in the API access logs for slow or failing requests. Worker task presence alone cannot detect a hung job.

Run npm ci and npm test inside frontend for the pager and browser workflow tests. They use installed Chrome, ports 5187 and 8197, and a temporary SQLite database. The test API disables the dataset watcher and scheduler.

MAX_UPLOAD_MB defaults to 20 MiB per file. Allow 64 KiB additional multipart overhead. Apply a matching request cap and timeouts at the gateway. CSV, JSON and XLSX ledgers are supported. Convert older binary XLS files first. Text PDFs are limited to 100 pages. Extraction accepts at most two million text characters.

The API uses per-process 60-second IP windows for 300 GETs, 60 other HTTP requests and 30 WebSocket connections. Configure trusted proxies explicitly and enforce shared limits at the gateway for multiple workers. Collect uvicorn.error.security at INFO level. Access events contain route templates, status, client address and authenticated IDs. Restrict log access and retention.

Schedule state is persisted in the database. Workers lock the company and recheck due time inside the transaction. Failed work rolls back, records a failed run when the database is available and retries on the next minute tick. Monitor recurring failures. No worker runs while every API process is stopped. WebSocket delivery and the dataset watcher remain process-local. Prefer one API worker until folder watching and event fan-out are coordinated.


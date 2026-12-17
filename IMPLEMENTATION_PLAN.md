# Implementation plan

## Delivered in this build

- Greenfield project scaffold and documentation.
- Backend persistence, dataset-folder ingestion, import processing, matching, anomaly detection, approvals, audit, reports, automation, OCR adapter, and copilot fallback.
- REST API with dashboard/reconciliation/import/rules/approvals/reports/automation endpoints.
- React/Vite fintech shell with all ten navigation destinations wired to live API data where applicable.
- Automated service tests and API smoke checks.

## Verification completed

- Root `pytest -q`: 7 passed.
- FastAPI TestClient smoke checks: health, dashboard, reconciliation run, matches, and copilot passed.
- Frontend `npm install` and `npm run build`: production bundle generated successfully.
- Live Uvicorn socket probing is environment-dependent in this sandbox; use the documented local startup commands for browser testing.

## Dataset restructuring

- Added `datasets/` with six controlled category directories matching the verified source plan.
- Added `datasets/SOURCES.yaml` with source, license, attribution, expected-file, and provenance metadata.
- Added a manifest-aware `GET /api/datasets/catalog` endpoint that reports only files physically present on disk.
- External datasets remain `planned_not_downloaded`; no source files are claimed or redistributed.
- Final verification after end-to-end workflow integration: 12 backend tests passed and the frontend production build succeeded.

## End-to-end workflow integration

- Reconciliation rows now include the latest match score, explanation, rule IDs, invoice details, and approval state.
- Approval decisions remain stable across later reconciliation runs and create audit entries.
- API writes publish WebSocket invalidation events; the client reconnects and retains a 15-second polling fallback.
- Invoice extraction can be reviewed and verified in the client; rules, dated exchange rates, and schedules have connected management workflows.
- The engine remains deterministic for matching and risk. Gemini is optional for Copilot explanations; image OCR, live FX feeds, external bank/ERP integrations, and predictive ML are outside the current implementation.

## Execution order

1. Establish shared contracts and bootstrap database.
2. Implement core services and dataset ingestion.
3. Add REST endpoints.
4. Build client shell and primary workflows.
5. Add secondary adapters (Gemini, OCR, scheduler) with safe fallbacks.
6. Run unit tests, API smoke tests, and production builds; fix integration issues.

## Acceptance gates

- Database initializes empty and imports only files supplied by the user.
- Known ground-truth scenarios match expected categories.
- Import preview and duplicate protection work.
- Dashboard and reconciliation pages display API-derived values.
- Approval actions write audit records.
- Reports are generated from stored rows.
- Missing optional services degrade honestly.
- No placeholder action claims success.


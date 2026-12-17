# Z-Reconcile technical architecture

## System shape

Z-Reconcile is a modular monorepo with a FastAPI service and a Vite/React client. The backend owns financial truth; the client is a query and command surface. Every imported record retains its source file and normalized representation. Derived results (matches, anomalies, risk, reports) are reproducible from stored inputs, rules, and exchange rates.

```text
React pages/components
        |              \
      Axios REST API   WebSocket invalidation events
        |
FastAPI routes -> Pydantic schemas -> services -> SQLAlchemy models -> SQLite
                         |-> datasets/ registry and provenance catalog
                                      |-> file processors / OCR
                                      |-> deterministic matching + anomalies
                                      |-> reports / scheduler / copilot
                                      |-> audit events
```

## Backend boundaries

- `app/models`: persistence entities and relationships.
- `app/schemas`: request/response contracts.
- `app/services`: business logic; no HTTP concerns.
- `app/api`: thin routes, validation, pagination, error mapping.
- `app/core`: settings, database, and empty-workspace bootstrap helpers.
- `tests`: service and API integration tests.

The initial database is SQLite, but models use portable SQLAlchemy types and explicit foreign keys so PostgreSQL migration is straightforward.

## Canonical data flow

1. Dataset registry: scan the six controlled `datasets/` categories against `datasets/SOURCES.yaml`; distinguish planned files from files physically present and retain provenance/license metadata.
2. Upload: validate extension/size, hash the file, reject duplicate hashes, preserve bytes and metadata.
3. Import: parse CSV/XLSX/JSON/PDF/image into a category-specific normalized record; record row-level errors.
4. Reconcile: run deterministic rules in stable priority order (reference exactness, amount tolerance, date tolerance, fuzzy party/description similarity); return score, category, explanation, and rule IDs.
5. Review: approvals change derived match state only; source records remain immutable. Every command creates an audit event.
6. Analyze: anomalies, dashboard metrics, risk indicators, and reports query stored records.

## Determinism and safety

- Amounts are stored as `Decimal`-compatible numeric values; original currency/amount are never overwritten.
- FX conversion uses a stored exchange-rate row and effective date.
- AI is advisory only. Copilot context is assembled from database aggregates and record IDs; fallback answers use deterministic query handlers.
- OCR extraction is a draft until a user verifies it.
- Low-confidence suggestions are never auto-approved.
- Match, invoice, and decision data is joined for the review queue; API mutations publish WebSocket invalidation events. The client also polls every 15 seconds when an event connection is unavailable.
- Recurring schedules are checked by the application process once per minute. They are not a durable distributed job queue; deploy a single backend worker or move scheduling to a shared queue before running multiple API instances.
- Exchange rates are manually managed, effective-dated values. Fallback rates are estimates, not a live feed.
- The document extractor reads PDF and text plus PNG/JPEG scans. PyMuPDF uses local English Tesseract data for scans and PDF pages lacking embedded text. Extracted fields require human verification. Risk counts remain rule-based.

## Independently testable modules

1. Bootstrap/configuration and schema lifecycle.
2. Dataset ingestion and ground-truth validation.
3. Import/normalization and file validation.
4. Matching engine and configurable rules.
5. Anomaly detection and FX conversion.
6. Approval/audit services.
7. OCR extraction adapter.
8. Copilot context/fallback and optional Gemini adapter.
9. Reporting and scheduled jobs.
10. REST API integration.
11. React shell/pages and API integration.

## Principal risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Ambiguous source columns | category-specific aliases plus preview/errors |
| False financial matches | deterministic scoring, tolerances, human approval, audit |
| OCR uncertainty | confidence/verification state and editable draft |
| Missing Gemini key | database-grounded fallback handlers and explicit config |
| SQLite concurrency | short transactions, scheduler guard, documented PostgreSQL path |
| Frontend/backend drift | shared endpoint contracts, API smoke tests, typed response shapes |
| Unloaded or unsuitable data mistaken for financial truth | explicit empty states, source-file metadata, row errors, and no generated ledger records |


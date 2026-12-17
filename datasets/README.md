# Z-Reconcile datasets

This directory is the controlled landing area for reconciliation inputs. It is intentionally separated from application code and from the backend's synthetic demo seed data.

## Status

The repository currently contains structure, documentation, provenance, and `.gitkeep` placeholders only. The verified external datasets are **planned / not downloaded**. Do not treat a placeholder as evidence that a source file has been obtained or licensed for redistribution.

## Categories

- `bank_statements/` — scanned statement PDFs and digital transaction data for OCR and normalization.
- `client_invoices/` — accounts-receivable invoices, payments, bank movements, and matching references.
- `vendor_invoices/` — Indian GST purchase records, vendor master data, JSON filings, and invoice PDFs.
- `payroll/` — salary master/register workbooks and salary-slip documents.
- `saas_subscriptions/` — customers, plans, subscriptions, invoices, and payments.
- `employee_expenses/` — employees, departments, expense reports, software licenses, and optional receipt OCR data.

See [`SOURCES.yaml`](SOURCES.yaml) for source status, expected files, license notes, and attribution requirements.

## Minimum data required by feature

| Feature | Required fields / examples |
| --- | --- |
| Confidence matching | transaction date, amount, currency, reference, description; invoice number, date, amount, customer/vendor |
| Anomaly and trend detection | at least 3–6 months of dated transactions, stable party/vendor identifiers, status, amount, and category |
| Conversational assistant | the normalized tables above plus match explanations, anomaly types, and approval comments |
| Human approvals and audit | stable record IDs, actor identity, role, action, timestamp, old/new status, and resolution comment |
| Multi-currency reconciliation | original amount/currency, transaction date, effective FX rate, and base currency |
| OCR invoice reader | PDF/image bytes plus invoice number, date, vendor, tax, total, and currency ground truth |
| Custom rules | rule name/type/config, priority, enabled flag, and enough historical dates/amounts to validate the rule |
| Recurring reconciliation | repeatable source files, an import checksum, schedule frequency, and notification/audit destination |

The planned categories intentionally cover these fields: bank statements and client invoices power matching; vendor invoices and GST fields power tax/OCR checks; payroll and expenses cover employee payouts; SaaS files provide recurring-frequency patterns. Keep a small labelled ground-truth set for every category so precision, false positives, OCR confidence, and anomaly recall can be measured before using real financial data.

## Ingestion rules

1. Download only from the source repository or dataset page recorded in `SOURCES.yaml`.
2. Preserve the source's license and attribution notices alongside downloaded data. Do not remove generator provenance from generated files.
3. Record the retrieval date, source revision or commit, checksum, and any transformation in the relevant category README or a future manifest entry.
4. Keep raw source files separate from normalized application imports. Raw files should retain their original format and filename where practical.
5. Validate that a source license covers generated outputs and redistribution before committing any data. If unclear, keep the data outside version control.
6. Treat PDFs and images as untrusted input: scan them, avoid executable content, and do not place credentials or personal data in this directory.

## Synthetic/demo separation

The backend's deterministic TechNova/demo seed data is generated for tests and local demonstrations. It is not a substitute for these planned source datasets and should not be mixed into the raw-data folders. Synthetic source data may be used after its own license and provenance are recorded; label it as synthetic in downstream imports and reports.


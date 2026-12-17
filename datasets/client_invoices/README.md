# Client invoices

Status: **planned / not downloaded**.

Primary planned source: R3n0va's Synthetic Accounting Data Generator on GitHub. The verification identifies MIT-licensed synthetic accounting data suitable for accounts-receivable normalization.

Expected files:

- `business_invoice.csv`
- `payment.csv`
- `bank_transaction.csv`
- `reconciliation_match.csv`
- `.gitkeep` (current placeholder)

This source models German businesses, so map fields into Z-Reconcile's normalized client-invoice schema rather than treating it as India-specific. Preserve the MIT notice and generator provenance for derived files.

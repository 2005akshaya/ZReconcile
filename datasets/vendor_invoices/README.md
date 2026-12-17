# Vendor invoices

Status: **planned / not downloaded**.

Primary planned source: AnujSureshkumar's Project Zero / Synthetic Indian Finance Data on GitHub. The verification identifies MIT-licensed synthetic Indian GST records, vendor master data, purchase registers, GSTR-2B JSON, and tax-invoice PDFs.

Expected files:

- `vendor_master.xlsx`
- `purchase_register.xlsx`
- `gstr2b.json`
- `invoices_pdf/` (expected PDF tax invoices)
- `.gitkeep` (current placeholder)

Preserve the MIT notice and generator provenance. Validate GSTIN/PAN, CGST/SGST/IGST, TDS, and reverse-charge fields during ingestion.

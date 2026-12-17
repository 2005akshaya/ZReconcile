import csv, hashlib, io, json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import SourceFile, BankTransaction, ClientInvoice, VendorInvoice, PayrollRecord, SaaSSubscription, EmployeeExpense
from app.services.audit import log

from app.services.uploads import LEDGER, validate

def _key(value):
    return "".join(ch for ch in str(value).lower() if ch.isalnum())

def _value(row, *names, default=None):
    normalized = {_key(key): value for key, value in row.items()}
    for name in names:
        value = normalized.get(_key(name))
        if value not in (None, ""):
            return value
    return default

def _date(row, *names):
    normalized = {_key(key): value for key, value in row.items()}
    for name in names:
        raw = str(normalized.get(_key(name)) or "").strip()
        if not raw: continue
        for fmt in ("%Y-%m-%d", "%Y-%m", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d"):
            try:
                if fmt == "%Y-%m-%d": return date.fromisoformat(raw)
                parsed = __import__("datetime").datetime.strptime(raw, fmt).date()
                return parsed.replace(day=1) if fmt == "%Y-%m" else parsed
            except ValueError:
                continue
    raise ValueError(f"Invalid date: {raw}")

def _amount(row, *names):
    raw = str(_value(row, *names, default="")).replace(",", "").replace("₹", "").replace("$", "").strip()
    if not raw:
        raise ValueError("Missing amount")
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError("Invalid amount") from exc
    if not value.is_finite() or value.copy_abs() >= 10**16:
        raise ValueError("Invalid amount")
    return value

def import_csv(db: Session, company_id: int, filename: str, content: bytes, category: str):
    ext = validate(filename, content, LEDGER)
    supported_categories = {"bank_statements", "client_invoices", "vendor_invoices", "payroll", "saas_subscriptions", "employee_expenses"}
    if category not in supported_categories:
        raise ValueError(f"Import category not supported: {category}")
    db.info["company_id"] = company_id
    raw = hashlib.sha256(content).hexdigest()
    digest = hashlib.sha256(f"{company_id}:{raw}".encode()).hexdigest()
    if db.scalar(select(SourceFile).where(SourceFile.company_id == company_id, SourceFile.sha256.in_([raw, digest]))):
        raise ValueError("Duplicate import: this file was already uploaded")
    sf = SourceFile(company_id=company_id, filename=filename, category=category, sha256=digest, status="processing"); db.add(sf); db.flush()
    default_currency = "INR"
    if ext == "json":
        try:
            payload = json.loads(content.decode("utf-8-sig"))
        except (json.JSONDecodeError, RecursionError) as exc:
            raise ValueError("Invalid JSON") from exc
        if isinstance(payload, dict) and isinstance(payload.get("transactions"), list):
            default_currency = payload.get("currency", "INR")
            rows = payload["transactions"]
        else:
            rows = payload.get("rows") if isinstance(payload, dict) else payload
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("JSON import must contain an array of row objects")
    elif ext in {"xlsx", "xls"}:
        try:
            from openpyxl import load_workbook
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            sheet = workbook.active
            values = []
            try:
                if (sheet.max_row or 0) > 100001 or (sheet.max_column or 0) > 256:
                    raise ValueError("Worksheet too large")
                for row in sheet.values:
                    if len(values) >= 100001 or len(row) > 256:
                        raise ValueError("Worksheet too large")
                    values.append(row)
            finally:
                workbook.close()
            headers = [str(value).strip() if value is not None else "" for value in values[0]] if values else []
            rows = [dict(zip(headers, row)) for row in values[1:]]
        except ImportError as exc:
            raise ValueError("XLSX imports require openpyxl") from exc
        except Exception as exc:
            raise ValueError("Invalid or oversized spreadsheet") from exc
    else:
        try:
            rows = []
            for row in csv.DictReader(io.StringIO(content.decode("utf-8-sig")), strict=True):
                if len(rows) >= 100000 or len(row) > 256 or None in row:
                    raise ValueError("Invalid or oversized CSV")
                rows.append(row)
        except csv.Error as exc:
            raise ValueError("Invalid CSV") from exc
    if not rows or len(rows) > 100000:
        raise ValueError("Expected 1 to 100000 data rows")
    ok = 0
    for row in rows:
        try:
            if default_currency and not _value(row, "currency", "ccy"):
                row = {**row, "currency": default_currency}
            if category == "bank_statements":
                item = BankTransaction(company_id=company_id, transaction_date=_date(row, "date", "transaction_date", "value_date", "booking_date"), reference=_value(row, "reference", "reference_text", "transaction_id", "id", "document_number"), description=_value(row, "description", "narrative", "memo", "details", "transaction_type", default="Imported transaction"), amount=_amount(row, "amount", "transaction_amount", "value", "debit", "credit"), currency=_value(row, "currency", "currency_code", "ccy", default="INR"), source_file_id=sf.id)
            elif category == "client_invoices":
                invoice_date = _date(row, "invoice_date", "date", "issue_date")
                item = ClientInvoice(company_id=company_id, invoice_number=_value(row, "invoice_number", "invoice_no", "invoice_id", "document_number", "number", default=f"ROW-{ok + 1}"), client_name=_value(row, "client_name", "customer", "customer_name", "client", "buyer", "party", "client_id", default="Unknown"), invoice_date=invoice_date, due_date=_date(row, "due_date", "payment_due") if _value(row, "due_date", "payment_due") else invoice_date, amount=_amount(row, "amount", "total", "total_amount", "gross_amount", "net_amount", "gross_amount_eur"), currency=_value(row, "currency", "currency_code", "ccy", default="INR"))
            elif category == "vendor_invoices":
                invoice_date = _date(row, "invoice_date", "date", "issue_date")
                item = VendorInvoice(company_id=company_id, invoice_number=_value(row, "invoice_number", "invoice_no", "invoice_id", "document_number", "number", default=f"ROW-{ok + 1}"), vendor_name=_value(row, "vendor_name", "vendor", "supplier", "seller", "party", default="Unknown"), invoice_date=invoice_date, due_date=_date(row, "due_date", "payment_due") if _value(row, "due_date", "payment_due") else invoice_date, amount=_amount(row, "amount", "total", "total_amount", "gross_amount", "net_amount", "invoice_total"), currency=_value(row, "currency", "currency_code", "ccy", default="INR"))
            elif category == "payroll":
                item = PayrollRecord(company_id=company_id, employee_name=_value(row, "employee_name", "employee", "name", default="Unknown"), pay_date=_date(row, "pay_date", "pay_month", "date", "payment_date"), amount=_amount(row, "amount", "net_pay", "salary", "net_salary"), currency=_value(row, "currency", "currency_code", "ccy", default="INR"))
            elif category == "saas_subscriptions":
                item = SaaSSubscription(company_id=company_id, vendor_name=_value(row, "vendor_name", "vendor", "provider", "merchant", default="Unknown"), billing_date=_date(row, "billing_date", "date", "invoice_date"), amount=_amount(row, "amount", "total", "price", "subscription_amount"), currency=_value(row, "currency", "ccy", default="INR"))
            else:
                item = EmployeeExpense(company_id=company_id, employee_name=_value(row, "employee_name", "employee", "name", default="Unknown"), expense_date=_date(row, "expense_date", "date", "submitted_date"), description=_value(row, "description", "category", "merchant", default="Imported expense"), amount=_amount(row, "amount", "total", "expense_amount", "value"), currency=_value(row, "currency", "ccy", default="INR"))
            item.currency = str(_value(row, "currency_code", "currency", "ccy", default="INR")).strip().upper()
            if len(item.currency) != 3 or not item.currency.isascii() or not item.currency.isalpha():
                raise ValueError("Invalid currency code")
            if item.amount != item.amount.quantize(Decimal("0.01")):
                raise ValueError("Amount exceeds two decimal places")
            db.add(item); ok += 1
        except (InvalidOperation, KeyError, ValueError, TypeError, AttributeError):
            sf.records_failed += 1
    if not ok:
        raise ValueError("No valid rows for this category")
    sf.records_ok = ok; sf.status = "completed" if sf.records_failed == 0 else "completed_with_errors"; log(db, "import_completed", "source_file", sf.id, new={"records_ok": ok, "records_failed": sf.records_failed}); db.commit(); return sf


from datetime import datetime, date
from decimal import Decimal
from typing import Literal
from pydantic import ValidationError
from fastapi import APIRouter, BackgroundTasks, Depends, Request, UploadFile, File, HTTPException, Query, WebSocket
from fastapi.responses import Response, StreamingResponse
import json
import time
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.access import authorize
from app.services.dataset_ingest import ingest_dataset_folder
from app.models import *
from app.schemas import RuleIn, RuleUpdate, ApprovalIn, CopilotIn, ScheduleIn, ScheduleUpdate, ExtractedDocumentUpdate, ExchangeRateIn
from app.services.matching import reconcile
from app.services.anomaly import detect
from app.services.imports import import_csv
from app.services.uploads import LEDGER, DOCUMENT, read_upload
from app.services.audit import log
from app.services.copilot import answer
from app.services.ocr import extract_invoice_fields
from app.services.reports import csv_report
from app.services.scheduler import run_schedule, lock_company
from app.services.realtime import websocket_handler, manager

router = APIRouter(prefix="/api", dependencies=[Depends(authorize)])
public = APIRouter(prefix="/api")

class Page:
    def __init__(self, response: Response, limit: int = Query(100, ge=1, le=500),
                 offset: int = Query(0, ge=0, le=2147483647)):
        self.response, self.limit, self.offset = response, limit, offset

    def fetch(self, db, query, *, joined=False):
        result = db.execute(query.offset(self.offset).limit(self.limit + 1))
        rows = result.all() if joined else result.scalars().all()
        self.response.headers["X-Has-More"] = "true" if len(rows) > self.limit else "false"
        return rows[:self.limit]


def company_id(db): return db.info["company_id"]

@router.get("/me")
def me(db: Session = Depends(get_db)):
    return {k: db.info[k] for k in ("actor", "company_id", "role")}

@public.websocket("/ws")
async def realtime_socket(websocket: WebSocket):
    await websocket_handler(websocket)

@public.get("/health")
def health(request: Request, ready: bool = False):
    if ready:
        from app.core.database import engine
        from app.manage import REVISIONS
        from sqlalchemy import text
        with engine.connect() as conn:
            versions = list(conn.scalars(text("SELECT version FROM schema_revisions ORDER BY version")))
        workers = getattr(request.app.state, "workers", ())
        if versions != list(range(1, len(REVISIONS)+1)) or not workers or any(t.done() for t in workers):
            raise HTTPException(503, "Service not ready")
    return {"status": "ok", "service": "z-reconcile-backend"}

@router.get("/companies")
def companies(db: Session = Depends(get_db)): return db.scalars(select(Company).where(Company.id == company_id(db))).all()

@router.get("/performance")
def performance(db: Session = Depends(get_db)):
    if db.info["role"] != "admin":
        raise HTTPException(403, "Administrator access required")
    from app.core.performance import snapshot
    return snapshot(company_id(db))


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    cid = company_id(db); total = db.scalar(select(func.count(BankTransaction.id)).where(BankTransaction.company_id == cid)) or 0
    matched = db.scalar(select(func.count(BankTransaction.id)).where(BankTransaction.company_id == cid, BankTransaction.status == "matched")) or 0
    unmatched = db.scalar(select(func.count(BankTransaction.id)).where(BankTransaction.company_id == cid, BankTransaction.status == "unmatched")) or 0
    pending = db.scalar(select(func.count(Match.id)).join(BankTransaction).where(BankTransaction.company_id == cid, Match.status == "suggested")) or 0
    open_count = db.scalar(select(func.count(Anomaly.id)).where(
        Anomaly.company_id == cid, Anomaly.status == "open"))
    company = db.get(Company, cid)
    runs = db.scalars(
        select(ReconciliationRun)
        .where(ReconciliationRun.company_id == cid, ReconciliationRun.status == "completed")
        .order_by(ReconciliationRun.completed_at.desc(), ReconciliationRun.id.desc())
        .limit(12)
    ).all()
    trend = []
    for run in reversed(runs):
        evaluated = run.matched_count + run.unmatched_count
        trend.append(round(run.matched_count / evaluated * 100, 2) if evaluated else 0)
    return {"company": company.name, "is_demo": company.is_demo, "total_transactions": total, "matched_transactions": matched, "unmatched_transactions": unmatched, "reconciliation_rate": round(matched / total * 100, 2) if total else 0, "pending_approvals": pending, "open_anomalies": open_count, "trend": trend}

@router.post("/datasets/ingest")
def ingest_datasets(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    result = ingest_dataset_folder(db)
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "dataset_updated"})
    return result

@router.get("/transactions")
def transactions(status: Literal["matched","unmatched","potential","review"] | None = None,
                 q: str | None = Query(None, min_length=1, max_length=100), pending: bool = False, page: Page = Depends(), db: Session = Depends(get_db)):
    cid = company_id(db)
    latest_match_id = (
        select(func.max(Match.id))
        .where(Match.transaction_id == BankTransaction.id)
        .correlate(BankTransaction)
        .scalar_subquery()
    )
    query = (
        select(BankTransaction, Match, ClientInvoice)
        .outerjoin(Match, Match.id == latest_match_id)
        .outerjoin(ClientInvoice, (ClientInvoice.id == Match.invoice_id) & (ClientInvoice.company_id == cid))
        .where(BankTransaction.company_id == cid)
        .order_by(BankTransaction.transaction_date.desc(), BankTransaction.id.desc())
    )
    if status:
        query = query.where(BankTransaction.status == status)
    if q:
        query = query.where(or_(*(field.icontains(q.strip(), autoescape=True) for field in (
            BankTransaction.reference, BankTransaction.description, ClientInvoice.invoice_number, ClientInvoice.client_name))))
    if pending:
        query = query.where(Match.status == "suggested")
    records = page.fetch(db, query, joined=True)
    return [
        {
            "id": tx.id,
            "company_id": tx.company_id,
            "transaction_date": tx.transaction_date,
            "reference": tx.reference,
            "description": tx.description,
            "amount": tx.amount,
            "currency": tx.currency,
            "exchange_rate": tx.exchange_rate,
            "source_file_id": tx.source_file_id,
            "status": tx.status,
            "match_id": match.id if match else None,
            "score": match.score if match else None,
            "match_category": match.category if match else None,
            "match_status": match.status if match else None,
            "explanation": match.explanation if match else "No reconciliation run has evaluated this transaction.",
            "rule_ids": match.rule_ids if match else [],
            "invoice": (
                {
                    "id": invoice.id,
                    "invoice_number": invoice.invoice_number,
                    "client_name": invoice.client_name,
                    "amount": invoice.amount,
                    "currency": invoice.currency,
                    "status": invoice.status,
                }
                if invoice
                else None
            ),
        }
        for tx, match, invoice in records
    ]

@router.get("/invoices")
def invoices(q: str | None = Query(None, min_length=1, max_length=100), page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(ClientInvoice).where(ClientInvoice.company_id == company_id(db)))
    if q:
        query = query.where(or_(ClientInvoice.invoice_number.icontains(q.strip(), autoescape=True),
                                ClientInvoice.client_name.icontains(q.strip(), autoescape=True)))
    return page.fetch(db, query.order_by(ClientInvoice.id.desc()))

@router.post("/reconciliation/run")
def run_reconciliation(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    lock_company(db, company_id(db))
    cid = company_id(db); matches = reconcile(db, cid); anomalies = detect(db, cid); completed_at = datetime.utcnow(); run = ReconciliationRun(company_id=cid, status="completed", matched_count=sum(x.status == "approved" or x.category == "matched" and x.status == "suggested" for x in matches), unmatched_count=sum(x.status == "rejected" or x.category == "unmatched" and x.status == "suggested" for x in matches), started_at=completed_at, completed_at=completed_at); db.add(run); log(db, "reconciliation_run", "reconciliation_run", "pending", new={"matches": len(matches), "anomalies": len(anomalies)}); db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "reconciliation_completed", "run_id": run.id})
    return {"run_id": run.id, "matches": len(matches), "anomalies": len(anomalies)}

@router.get("/matches")
def matches(page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(Match)
        .join(BankTransaction, Match.transaction_id == BankTransaction.id)
        .where(BankTransaction.company_id == company_id(db))
        .order_by(Match.score.desc()))
    return page.fetch(db, query.order_by(Match.id.desc()))

@router.post("/matches/{match_id}/approval")
def approve(match_id: int, payload: ApprovalIn, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    lock_company(db, company_id(db))
    item = db.get(Match, match_id)
    if not item or not db.scalar(select(BankTransaction.id).where(BankTransaction.id == item.transaction_id, BankTransaction.company_id == company_id(db))): raise HTTPException(404, "Match not found")
    if item.invoice_id is not None and not db.scalar(select(ClientInvoice.id).where(ClientInvoice.id == item.invoice_id, ClientInvoice.company_id == company_id(db))):
        raise HTTPException(404, "Invoice not found")
    if payload.action not in {"approve", "reject", "review"}: raise HTTPException(422, "action must be approve, reject, or review")
    if item.status in {"approved", "rejected"}:
        raise HTTPException(409, "Already decided. Refresh the queue.")
    old = {"status": item.status}; item.status = "approved" if payload.action == "approve" else "rejected" if payload.action == "reject" else "manual_review"
    tx = db.get(BankTransaction, item.transaction_id)
    if tx: tx.status = "matched" if payload.action == "approve" else "unmatched" if payload.action == "reject" else "review"
    db.add(Approval(match_id=match_id, action=payload.action, actor=db.info["actor"], comment=payload.comment)); log(db, "approval_action", "match", match_id, db.info["actor"], old, {"status": item.status}, payload.comment or ""); db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "approval_updated", "match_id": match_id, "action": payload.action})
    return item

@router.post("/matches/{match_id}/resolve")
def resolve_match(match_id: int, payload: ApprovalIn, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """Explicit human resolution alias used by discrepancy-review clients."""
    if payload.action not in {"approve", "reject", "review"}: raise HTTPException(422, "action must be approve, reject, or review")
    return approve(match_id, payload, background_tasks, db)

@router.get("/approvals")
def approvals(page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(Approval).join(Match).join(BankTransaction).where(BankTransaction.company_id == company_id(db)).order_by(Approval.created_at.desc()))
    return page.fetch(db, query.order_by(Approval.id.desc()))

@router.get("/anomalies")
def anomalies(open_only: bool = False, page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(Anomaly).where(Anomaly.company_id == company_id(db)).order_by(Anomaly.created_at.desc()))
    if open_only:
        query = query.where(Anomaly.status == "open")
    return page.fetch(db, query.order_by(Anomaly.id.desc()))

@router.post("/imports")
async def upload(category: str, background_tasks: BackgroundTasks, file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        result = import_csv(db, company_id(db), file.filename or "upload.csv", await read_upload(file, LEDGER), category)
        if background_tasks:
            background_tasks.add_task(manager.broadcast, company_id(db), {"type": "dataset_updated", "source": "upload", "file_id": result.id})
        return result
    except ValueError as e: raise HTTPException(400, str(e))

# Each entry specifies the ledger date, searchable columns and supported statuses.
RECORDS = {
    "bank_statements": (BankTransaction, "transaction_date", ("description", "reference"),
                        ("matched", "potential", "unmatched", "review")),
    "client_invoices": (ClientInvoice, "invoice_date", ("invoice_number", "client_name"), ("pending", "paid", "overdue")),
    "vendor_invoices": (VendorInvoice, "invoice_date", ("invoice_number", "vendor_name"), ("pending", "paid", "overdue")),
    "payroll": (PayrollRecord, "pay_date", ("employee_name",), ()),
    "saas_subscriptions": (SaaSSubscription, "billing_date", ("vendor_name",), ()),
    "employee_expenses": (EmployeeExpense, "expense_date", ("employee_name", "description"), ()),
}


@router.get("/imports/{category}/records")
def import_records(
    category: str, page: Page = Depends(), db: Session = Depends(get_db),
    q: str = Query("", max_length=200), currency: str | None = Query(None, pattern="^[A-Za-z]{3}$"),
    date_from: date | None = None, date_to: date | None = None,
    min_amount: Decimal | None = Query(None, max_digits=18, decimal_places=2),
    max_amount: Decimal | None = Query(None, max_digits=18, decimal_places=2),
    status: str | None = None,
):
    if db.info["role"] != "admin":
        raise HTTPException(403, "Administrator access required")
    if category not in RECORDS:
        raise HTTPException(404, "Unknown import category")
    model, date_field, fields, statuses = RECORDS[category]
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "Start date must be on or before end date")
    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        raise HTTPException(422, "Minimum amount exceeds maximum amount")
    day = getattr(model, date_field)
    query = select(model).where(model.company_id == company_id(db))
    if q.strip():
        query = query.where(or_(*(getattr(model, field).icontains(q.strip(), autoescape=True) for field in fields)))
    if currency:
        query = query.where(model.currency == currency.upper())
    if status is not None:
        if status not in statuses:
            raise HTTPException(422, "Unsupported status for this category")
        query = query.where(model.status == status)
    if date_from:
        query = query.where(day >= date_from)
    if date_to:
        query = query.where(day <= date_to)
    if min_amount is not None:
        query = query.where(model.amount >= min_amount)
    if max_amount is not None:
        query = query.where(model.amount <= max_amount)
    rows = page.fetch(db, query.order_by(model.id.desc()))
    columns = ["id", date_field, *fields, "currency"]
    if statuses:
        columns.append("status")
    if date_field == "invoice_date":
        columns.append("due_date")
    return [{**{field: getattr(row, field) for field in columns}, "amount": str(row.amount)} for row in rows]


@router.get("/imports")
def list_imports(category: str | None = None, page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(SourceFile).where(SourceFile.company_id == company_id(db)).order_by(SourceFile.uploaded_at.desc()))
    if category is not None:
        query = query.where(SourceFile.category == category)
    return page.fetch(db, query.order_by(SourceFile.id.desc()))

@router.post("/ocr/extract")
async def ocr(background_tasks: BackgroundTasks, file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        from starlette.concurrency import run_in_threadpool
        content = await read_upload(file, DOCUMENT)
        result = await run_in_threadpool(extract_invoice_fields, file.filename, content)
    except RuntimeError as exc:
        raise HTTPException(503, "OCR unavailable. Check the English language data.") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    item = ExtractedDocument(company_id=company_id(db), filename=file.filename or "document", fields=result["fields"], confidence=result["confidence"]); db.add(item); db.flush()
    log(db, "ocr_extracted", "extracted_document", item.id, new={"filename": item.filename, "confidence": result["confidence"], "fields": result["fields"]}, explanation="Extracted fields are an unverified draft.")
    db.commit()
    if background_tasks:
        background_tasks.add_task(manager.broadcast, company_id(db), {"type": "ocr_document_created", "document_id": item.id})
    return {"id": item.id, "filename": item.filename, **result}

@router.get("/ocr/documents")
def ocr_documents(page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(ExtractedDocument).where(ExtractedDocument.company_id == company_id(db)).order_by(ExtractedDocument.created_at.desc()))
    return page.fetch(db, query.order_by(ExtractedDocument.id.desc()))

@router.post("/copilot")
def copilot(payload: CopilotIn, db: Session = Depends(get_db)): return answer(db, company_id(db), payload.question)

@router.post("/copilot/stream")
def copilot_stream(payload: CopilotIn, db: Session = Depends(get_db)):
    """Stream a live, database-grounded copilot answer to the browser."""
    def events():
        yield f"data: {json.dumps({'type': 'status', 'text': 'Reading current ledger data…'})}\n\n"
        result = answer(db, company_id(db), payload.question)
        text = result["answer"]
        for index in range(0, len(text), 24):
            yield f"data: {json.dumps({'type': 'delta', 'text': text[index:index + 24]})}\n\n"
            time.sleep(0.01)
        yield f"data: {json.dumps({'type': 'done', 'provider': result.get('provider', 'database'), 'grounded': True, 'generated_at': result.get('generated_at')})}\n\n"
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

@router.get("/rules")
def rules(page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(ReconciliationRule).where(ReconciliationRule.company_id == company_id(db)))
    return page.fetch(db, query.order_by(ReconciliationRule.id.desc()))

@router.post("/rules")
def add_rule(payload: RuleIn, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    if payload.rule_type not in {"amount_tolerance", "date_tolerance", "aged_transaction", "transaction_age"}:
        raise HTTPException(422, "Unsupported rule_type")
    item = ReconciliationRule(company_id=company_id(db), **payload.model_dump()); db.add(item); log(db, "rule_created", "rule", "pending", new=payload.model_dump()); db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "rule_updated", "rule_id": item.id})
    return item

@router.patch("/rules/{rule_id}")
def update_rule(rule_id: int, payload: RuleUpdate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    item = db.get(ReconciliationRule, rule_id)
    if not item or item.company_id != company_id(db): raise HTTPException(404, "Rule not found")
    old = {"name": item.name, "rule_type": item.rule_type, "config": item.config, "enabled": item.enabled, "priority": item.priority}
    changes = payload.model_dump(exclude_unset=True)
    try:
        RuleIn.model_validate({**old, **changes})
    except ValidationError as exc:
        raise HTTPException(422, exc.errors()[0]["msg"]) from exc
    for key, value in changes.items(): setattr(item, key, value)
    if "rule_type" in changes and item.rule_type not in {"amount_tolerance", "date_tolerance", "aged_transaction", "transaction_age"}:
        raise HTTPException(422, "Unsupported rule_type")
    log(db, "rule_updated", "rule", rule_id, new=changes, previous=old); db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "rule_updated", "rule_id": rule_id})
    return item

@router.delete("/rules/{rule_id}", status_code=204)
def delete_rule(rule_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    item = db.get(ReconciliationRule, rule_id)
    if not item or item.company_id != company_id(db): raise HTTPException(404, "Rule not found")
    db.delete(item); log(db, "rule_deleted", "rule", rule_id); db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "rule_updated", "rule_id": rule_id})

@router.get("/audit-logs")
def audit_logs(page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(AuditLog).where(AuditLog.company_id == company_id(db)).order_by(AuditLog.created_at.desc()))
    return page.fetch(db, query.order_by(AuditLog.id.desc()))

@router.get("/reports/{report_type}.csv")
def report(report_type: str, db: Session = Depends(get_db)):
    if report_type not in {"reconciliation", "anomalies"}: raise HTTPException(404, "Report not found")
    return Response(csv_report(db, company_id(db), report_type), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={report_type}.csv"})

@router.get("/risk")
def risk(db: Session = Depends(get_db)):
    cid = company_id(db); high = db.scalar(select(func.count(Anomaly.id)).where(Anomaly.company_id == cid, Anomaly.severity == "high", Anomaly.status == "open")) or 0; open_count = db.scalar(select(func.count(Anomaly.id)).where(Anomaly.company_id == cid, Anomaly.status == "open")) or 0
    by_type = db.execute(select(Anomaly.anomaly_type, func.count(Anomaly.id)).where(Anomaly.company_id == cid, Anomaly.status == "open").group_by(Anomaly.anomaly_type)).all()
    return {"high_risk_anomalies": high, "open_anomalies": open_count, "patterns": [{"type": kind, "count": count} for kind, count in by_type], "trend": [{"period": "current", "open_anomalies": open_count, "high_risk": high}]}

@router.get("/automation")
def automation(page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(Schedule).where(Schedule.company_id == company_id(db)))
    return page.fetch(db, query.order_by(Schedule.id.desc()))

@router.post("/automation")
def add_schedule(payload: ScheduleIn, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    if payload.frequency not in {"daily", "weekly", "monthly"}: raise HTTPException(422, "frequency must be daily, weekly, or monthly")
    item = Schedule(company_id=company_id(db), **payload.model_dump()); db.add(item); db.flush()
    log(db, "schedule_created", "schedule", item.id, new=payload.model_dump())
    db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "schedule_updated", "schedule_id": item.id})
    return item

@router.patch("/automation/{schedule_id}")
def update_schedule(schedule_id: int, payload: ScheduleUpdate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    item = db.get(Schedule, schedule_id)
    if not item or item.company_id != company_id(db): raise HTTPException(404, "Schedule not found")
    changes = payload.model_dump(exclude_unset=True)
    previous = {"name": item.name, "frequency": item.frequency, "enabled": item.enabled}
    for key, value in changes.items(): setattr(item, key, value)
    log(db, "schedule_updated", "schedule", schedule_id, new=changes, previous=previous)
    db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "schedule_updated", "schedule_id": schedule_id})
    return item

@router.post("/automation/{schedule_id}/run")
def schedule_run(schedule_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    item = db.get(Schedule, schedule_id)
    if not item or item.company_id != company_id(db): raise HTTPException(404, "Schedule not found")
    run = run_schedule(db, item)
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "schedule_completed", "schedule_id": schedule_id})
    return run

@router.post("/ocr/{document_id}/verify")
def verify_ocr(document_id: int, payload: ExtractedDocumentUpdate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    item = db.get(ExtractedDocument, document_id)
    if not item or item.company_id != company_id(db): raise HTTPException(404, "Extracted document not found")
    previous = {"fields": item.fields, "verified": item.verified}
    if payload.fields is not None: item.fields = payload.fields
    item.verified = payload.verified
    log(db, "ocr_document_verified", "extracted_document", document_id, previous=previous, new={"fields": item.fields, "verified": item.verified}, explanation="User-verified invoice extraction.")
    db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "ocr_document_updated", "document_id": document_id})
    return item

@router.get("/exchange-rates")
def exchange_rates(page: Page = Depends(), db: Session = Depends(get_db)):
    query = (select(ExchangeRate)
        .where(ExchangeRate.company_id == company_id(db))
        .order_by(ExchangeRate.effective_date.desc(), ExchangeRate.currency))
    return page.fetch(db, query.order_by(ExchangeRate.id.desc()))

@router.post("/exchange-rates")
def set_exchange_rate(payload: ExchangeRateIn, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    cid = company_id(db)
    item = db.scalar(
        select(ExchangeRate).where(
            ExchangeRate.company_id == cid,
            ExchangeRate.currency == payload.currency,
            ExchangeRate.effective_date == payload.effective_date,
        )
    )
    if item:
        item.rate_to_inr = payload.rate_to_inr
        action = "exchange_rate_updated"
    else:
        item = ExchangeRate(company_id=cid, **payload.model_dump())
        db.add(item)
        action = "exchange_rate_created"
    log(db, action, "exchange_rate", f"{payload.currency}:{payload.effective_date}", new=payload.model_dump(mode="json"))
    db.commit()
    background_tasks.add_task(manager.broadcast, company_id(db), {"type": "exchange_rates_updated", "currency": payload.currency})
    return item


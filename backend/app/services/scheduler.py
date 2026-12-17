import logging
from datetime import datetime, timedelta
from sqlalchemy import update
from sqlalchemy.orm import Session
from app.models import Schedule, ReconciliationRun, Company
from app.services.matching import reconcile
from app.services.anomaly import detect
from app.services.audit import log

logger = logging.getLogger(__name__)

def _schedule_due(schedule: Schedule, now: datetime) -> bool:
    if not schedule.enabled:
        return False
    if not schedule.last_run_at:
        return True
    intervals = {"daily": timedelta(days=1), "weekly": timedelta(days=7), "monthly": timedelta(days=30)}
    return now - schedule.last_run_at >= intervals.get(schedule.frequency, timedelta(days=36500))


def lock_company(db, company_id):
    # A real write obtains a transaction lock even on SQLite. PostgreSQL
    # serializes only runs targeting the same workspace.
    db.execute(update(Company).where(Company.id == company_id).values(name=Company.name))


def run_schedule(db: Session, schedule: Schedule, *, automatic=False):
    owner = schedule.company_id
    db.info["company_id"] = owner
    lock_company(db, owner)
    db.refresh(schedule, with_for_update=True)
    if automatic and not _schedule_due(schedule, datetime.utcnow()):
        db.rollback()
        return None
    run = ReconciliationRun(company_id=owner, status="running")
    db.add(run)
    db.flush()
    try:
        with db.begin_nested():
            matches = reconcile(db, owner)
            anomalies = detect(db, owner)
            run.matched_count = sum(m.status == "approved" or
                (m.category == "matched" and m.status == "suggested") for m in matches)
            run.unmatched_count = sum(m.status == "rejected" or
                (m.category == "unmatched" and m.status == "suggested") for m in matches)
            log(db, "schedule_notification", "schedule", schedule.id,
                new={"matches": len(matches), "new_anomalies": len(anomalies)})
    except Exception as exc:
        run.status = schedule.last_status = "failed"
        run.completed_at = datetime.utcnow()
        log(db, "schedule_failed", "schedule", schedule.id, new={"error_type": type(exc).__name__})
        db.commit()
        logger.error("Scheduled reconciliation failed for schedule %s", schedule.id)
        raise
    run.status = schedule.last_status = "completed"
    run.completed_at = schedule.last_run_at = datetime.utcnow()
    db.commit()
    return run

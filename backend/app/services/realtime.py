import asyncio
import logging
from contextlib import suppress
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.core.config import BASE_DIR
from app.core.database import SessionLocal
from app.services.dataset_ingest import ingest_dataset_folder
from app.models import Schedule
from app.core.access import ORIGINS, dataset_owner, lookup
from app.services.scheduler import run_schedule, _schedule_due


class ConnectionManager:
    def __init__(self):
        self.connections = {}

    def disconnect(self, websocket: WebSocket):
        self.connections.pop(websocket, None)

    async def broadcast(self, company_id, message: dict):
        stale = []
        for connection, (owner, key) in list(self.connections.items()):
            if owner != company_id:
                continue
            try:
                with SessionLocal() as db:
                    user = lookup(db, key)
                    allowed = user and user.company_id == owner
                if not allowed:
                    await connection.close(code=1008)
                    stale.append(connection)
                else:
                    await connection.send_json(message)
            except Exception:
                stale.append(connection)
        for connection in stale:
            self.disconnect(connection)


manager = ConnectionManager()
logger = logging.getLogger(__name__)


def dataset_signature(root: Path | None = None):
    root = root or BASE_DIR.parent / "datasets"
    if not root.is_dir():
        return ()
    return tuple(sorted((str(path.relative_to(root)), path.stat().st_size, path.stat().st_mtime_ns) for path in root.rglob("*") if path.is_file() and path.name != ".gitkeep"))


async def watch_datasets(stop_event: asyncio.Event):
    previous = None
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=5)
        except asyncio.TimeoutError:
            pass
        if stop_event.is_set():
            break
        try:
            current = dataset_signature()
            if current == previous:
                continue
            with SessionLocal() as db:
                owner = dataset_owner(db)
                if not owner:
                    continue
                ingest_dataset_folder(db)
            previous = current
            await manager.broadcast(owner, {"type": "dataset_updated"})
        except Exception as exc:
            logger.error("Dataset refresh failed (%s), will retry", type(exc).__name__)


def run_due_jobs():
    changes = {}
    with SessionLocal() as db:
        jobs = db.scalars(select(Schedule).where(Schedule.enabled.is_(True))).all()
        now = datetime.utcnow()
        due = [(job.company_id, job.id) for job in jobs if _schedule_due(job, now)]
    for owner, job_id in due:
        with SessionLocal() as db:
            try:
                job = db.get(Schedule, job_id)
                if job and job.company_id == owner and run_schedule(db, job, automatic=True):
                    changes.setdefault(owner, ([], []))[0].append(job_id)
            except Exception as exc:
                db.rollback()
                changes.setdefault(owner, ([], []))[1].append(job_id)
                logger.error("Schedule %s failed (%s)", job_id, type(exc).__name__)
    return changes


async def run_schedules(stop_event: asyncio.Event):
    while not stop_event.is_set():
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=60)
        except asyncio.TimeoutError:
            pass
        if stop_event.is_set():
            break
        try:
            changes = await asyncio.to_thread(run_due_jobs)
        except Exception as exc:
            logger.error("Scheduler tick failed (%s), retrying next minute", type(exc).__name__)
            continue
        for owner, (completed, failed) in changes.items():
            await manager.broadcast(owner, {
                "type": "schedules_completed",
                "schedule_ids": completed,
                "failed_schedule_ids": failed,
            })


async def websocket_handler(websocket: WebSocket):
    origin = websocket.headers.get("origin")
    if origin and origin not in ORIGINS:
        await websocket.close(code=1008)
        return
    await websocket.accept()
    try:
        token = await asyncio.wait_for(websocket.receive_text(), timeout=5)
        with SessionLocal() as db:
            user = lookup(db, token)
            owner = user.company_id if user else None
        if not owner:
            await websocket.close(code=1008)
            return
        websocket.scope.update(user_id=user.id, company_id=owner)
        manager.connections[websocket] = (owner, token)
        await websocket.send_json({"type": "connected"})
        while True:
            await websocket.receive_text()
    except asyncio.TimeoutError:
        await websocket.close(code=1008)
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)

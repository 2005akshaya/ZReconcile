import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import engine
from app.core.access import ORIGINS, authorize
from app.core.guard import Guard
from fastapi import Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.api.employees import router as employees
from app.api.routes import router, public
from app.api.dataset_routes import router as dataset_router
from app.services.realtime import watch_datasets, run_schedules



@asynccontextmanager
async def lifespan(app):
    stop_event = asyncio.Event()
    watcher = asyncio.create_task(watch_datasets(stop_event))
    scheduler = asyncio.create_task(run_schedules(stop_event))
    app.state.workers = (watcher, scheduler)
    try:
        yield
    finally:
        stop_event.set()
        watcher.cancel()
        scheduler.cancel()
        with suppress(asyncio.CancelledError):
            await watcher
        with suppress(asyncio.CancelledError):
            await scheduler

app = FastAPI(title="Z-Reconcile API", version="1.0.0", description="Explainable financial reconciliation by z3Connect", lifespan=lifespan)
app.add_middleware(Guard)
app.add_middleware(CORSMiddleware, expose_headers=['X-Has-More'], allow_origins=ORIGINS, allow_credentials=False, allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"])
app.include_router(router)
app.include_router(public)
app.include_router(employees)
app.include_router(dataset_router, dependencies=[Depends(authorize)])


@app.exception_handler(RequestValidationError)
async def validation_failure(request, exc):
    if request.url.path.startswith("/api/auth/"):
        return JSONResponse({"detail": "Check your email and all required fields."}, 422)
    return await request_validation_exception_handler(request, exc)


@app.exception_handler(SQLAlchemyError)
async def database_failure(request, exc):
    if isinstance(exc, IntegrityError):
        return JSONResponse({"detail": "Record conflict. Refresh and check for duplicates."}, 409)
    return JSONResponse({"detail": "Database unavailable. Please retry shortly."}, 503)

"""Bound request bodies before multipart parsing and log safe request metadata."""
import json
import logging
import time
from collections import OrderedDict
from threading import Lock

from starlette.exceptions import HTTPException
from starlette.requests import HTTPConnection
from starlette.responses import JSONResponse
from app.core.config import MAX_UPLOAD_MB
from app.core.performance import record

logger = logging.getLogger("uvicorn.error.security")
MAX_BYTES = MAX_UPLOAD_MB * 1024 * 1024
if MAX_BYTES <= 0:
    raise ValueError("MAX_UPLOAD_MB must be positive")


class Window:
    def __init__(self):
        self.entries = OrderedDict()
        self.lock = Lock()

    def allow(self, key, limit, clock=time.monotonic):
        with self.lock:
            now = clock()
            start, count = self.entries.pop(key, (now, 0))
            if now - start >= 60:
                start, count = now, 0
            self.entries[key] = (start, count + 1)
            if len(self.entries) > 10000:
                self.entries.popitem(last=False)
            return count < limit


class Guard:
    def __init__(self, app):
        self.app = app
        self.window = Window()

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        request = HTTPConnection(scope)
        peer = request.client.host if request.client else "unknown"
        ws = scope["type"] == "websocket"
        method = scope.get("method", "WS")
        bucket = "socket" if ws else "read" if method == "GET" else "write"
        if scope["path"].rstrip("/") in {"/api/auth/login", "/api/auth/signup"}:
            bucket = "authentication"
        limit = {"socket": 30, "read": 300, "write": 60, "authentication": 12}[bucket]
        started = time.monotonic()
        status = 500
        size = 0

        async def bounded():
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > MAX_BYTES + 65536:
                raise HTTPException(413, "Request too large")
            return message

        async def observe(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            if message["type"] == "websocket.close":
                status = message.get("code", 1000)
            if message["type"] == "websocket.accept":
                status = 101
            await send(message)

        try:
            if not self.window.allow((peer, bucket), limit):
                status = 429
                if ws:
                    return await send({"type": "websocket.close", "code": 1013})
                return await JSONResponse({"detail": "Too many requests"}, 429,
                                          headers={"Retry-After": "60"})(scope, receive, send)
            length = request.headers.get("content-length", "0")
            if not ws and (len(length) > 16 or not length.isdecimal() or int(length) > MAX_BYTES + 65536):
                return await JSONResponse({"detail": "Request too large"}, 413)(scope, receive, observe)
            await self.app(scope, bounded, observe)
        finally:
            elapsed = round((time.monotonic()-started)*1000, 2)
            if not ws:
                record(scope.get("company_id"), getattr(scope.get("route"), "path", "unmatched"), status, elapsed)
            logger.info(json.dumps({"event": "api_access", "duration_ms": elapsed, "method": method, "status": status,
                                    "route": getattr(scope.get("route"), "path", "unmatched"),
                                    "peer": peer, "user_id": scope.get("user_id"),
                                    "company_id": scope.get("company_id")}))

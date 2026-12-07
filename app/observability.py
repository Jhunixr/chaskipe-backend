"""Optional metrics and structured request events for a single API worker."""
from __future__ import annotations

import json
import logging
import os
from bisect import bisect_left
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from secrets import compare_digest
from threading import Lock
from time import monotonic, perf_counter, process_time
from uuid import uuid4

import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy.engine import make_url
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.config import settings
from app.services.store import current_backend

EVENTS = logging.getLogger("chaskipe.events")
BUCKETS = (0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10)


def log_event(level: int, event: str, **fields: object) -> None:
    EVENTS.log(level, json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "chaskipe-api",
        "level": logging.getLevelName(level),
        "event": event,
        **fields,
    }))


class RequestMetrics:
    def __init__(self) -> None:
        self.started = monotonic()
        self.lock = Lock()
        self.statuses: Counter[int] = Counter()
        self.buckets = [0] * (len(BUCKETS) + 1)
        self.total_seconds = 0.0

    def observe(self, status: int, seconds: float) -> None:
        with self.lock:
            self.statuses[status] += 1
            self.buckets[bisect_left(BUCKETS, seconds)] += 1
            self.total_seconds += seconds

    def render(self, postgres: bool) -> str:
        with self.lock:
            statuses = self.statuses.copy()
            buckets = self.buckets.copy()
            total_seconds = self.total_seconds
        lines = ["# TYPE chaskipe_http_requests_total counter"]
        for status, count in sorted(statuses.items()):
            lines.append(f'chaskipe_http_requests_total{{status="{status}"}} {count}')
        lines.append("# TYPE chaskipe_http_request_duration_seconds histogram")
        cumulative = 0
        for limit, count in zip((*BUCKETS, "+Inf"), buckets):
            cumulative += count
            lines.append(f'chaskipe_http_request_duration_seconds_bucket{{le="{limit}"}} {cumulative}')
        lines.extend([
            f"chaskipe_http_request_duration_seconds_count {cumulative}",
            f"chaskipe_http_request_duration_seconds_sum {total_seconds}",
            "# TYPE chaskipe_postgres_up gauge",
            f"chaskipe_postgres_up {int(postgres)}",
            "# TYPE chaskipe_uptime_seconds gauge",
            f"chaskipe_uptime_seconds {monotonic() - self.started}",
            "# TYPE chaskipe_process_cpu_seconds_total counter",
            f"chaskipe_process_cpu_seconds_total {process_time()}",
        ])
        if os.name == "posix" and Path("/proc/self/statm").exists():
            try:
                resident = int(Path("/proc/self/statm").read_text().split()[1])
                lines.extend(["# TYPE chaskipe_process_resident_bytes gauge",
                              f"chaskipe_process_resident_bytes {resident * os.sysconf('SC_PAGE_SIZE')}"])
            except (OSError, ValueError, IndexError):
                pass
        return "\n".join(lines) + "\n"


class ObserveRequests:
    def __init__(self, app: ASGIApp, metrics: RequestMetrics, slow_seconds: float) -> None:
        self.app = app
        self.metrics = metrics
        self.slow_seconds = slow_seconds

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] == "/ops/metrics":
            await self.app(scope, receive, send)
            return

        status = 500
        failed = False
        started = perf_counter()
        request_id = uuid4().hex

        async def observe_response(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                # El mismo id va al log y a la respuesta: asi un error visto
                # en la app se encuentra en el log de la API.
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, observe_response)
        except Exception:
            failed = True
            raise
        finally:
            elapsed = perf_counter() - started
            self.metrics.observe(status, elapsed)
            level = logging.INFO
            if failed or status >= 500:
                level = logging.ERROR
            elif status >= 400 or elapsed >= self.slow_seconds:
                level = logging.WARNING
            route = getattr(scope.get("route"), "path", None)
            log_event(level, "http_request", request_id=request_id,
                      route=route, status=status, duration_ms=round(elapsed * 1000, 2))


def postgres_reachable() -> bool:
    if current_backend() != "postgresql":
        return False
    try:
        url = make_url(settings.database_url)
        params = url.translate_connect_args(username="user", database="dbname")
        params.update(url.query)
        params.update(connect_timeout=3, options="-c statement_timeout=3000")
        with psycopg.connect(**params) as conn:
            conn.execute("SELECT 1")
        return True
    except (psycopg.Error, ValueError):
        return False


def install_observability(app: FastAPI) -> None:
    token = settings.metrics_token.strip()
    if not token:
        return
    slow_seconds = settings.slow_seconds
    if not 0 < slow_seconds < float("inf"):
        raise ValueError("CHASKIPE_SLOW_SECONDS debe ser mayor que cero y finito")

    metrics = RequestMetrics()
    app.add_middleware(ObserveRequests, metrics=metrics, slow_seconds=slow_seconds)

    @app.get("/ops/metrics", include_in_schema=False)
    def scrape(request: Request) -> Response:
        supplied = request.headers.get("authorization", "").encode("utf-8")
        if not compare_digest(supplied, f"Bearer {token}".encode("utf-8")):
            return Response(status_code=401, headers={"WWW-Authenticate": "Bearer"})
        postgres = postgres_reachable()
        if not postgres:
            log_event(logging.ERROR, "postgres_unavailable")
        return PlainTextResponse(metrics.render(postgres), media_type="text/plain; version=0.0.4")

    log_event(logging.INFO, "observability_enabled")

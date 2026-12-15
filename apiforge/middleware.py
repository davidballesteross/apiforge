"""Custom middleware: request id, timing, and a simple rate limiter."""

from __future__ import annotations

import time
import uuid
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from .logging import get_logger, request_id_ctx

log = get_logger("apiforge.request")


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach a correlation id, log the request, and add timing headers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        token = request_id_ctx.set(rid)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            request_id_ctx.reset(token)
        elapsed_ms = (time.perf_counter() - start) * 1000
        response.headers["x-request-id"] = rid
        response.headers["x-response-time-ms"] = f"{elapsed_ms:.1f}"
        log.info(
            "%s %s -> %s (%.1fms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """In-memory sliding-window rate limiter, keyed by client IP.

    Suitable for a single process. Behind multiple workers or instances, use a
    shared store (e.g. Redis) instead — the interface is intentionally small.
    """

    def __init__(self, app, *, max_requests: int, window_seconds: int):
        super().__init__(app)
        self.max_requests = max_requests
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._last_sweep = time.monotonic()

    def _sweep(self, now: float) -> None:
        """Forget clients whose most recent request is older than the window.

        Without this, every IP that ever called the API would keep an entry
        forever and memory would grow without bound. Runs at most once per
        window, so the cost is amortised across requests.
        """
        cutoff = now - self.window
        idle = [key for key, hits in self._hits.items() if not hits or hits[-1] < cutoff]
        for key in idle:
            del self._hits[key]
        self._last_sweep = now

    def _client_key(self, request: Request) -> str:
        return request.client.host if request.client else "anonymous"

    async def dispatch(self, request: Request, call_next) -> Response:
        if self.max_requests <= 0:  # disabled
            return await call_next(request)

        key = self._client_key(request)
        now = time.monotonic()
        if now - self._last_sweep >= self.window:
            self._sweep(now)
        hits = self._hits[key]

        # Drop timestamps outside the window.
        cutoff = now - self.window
        while hits and hits[0] < cutoff:
            hits.popleft()

        if len(hits) >= self.max_requests:
            retry_after = max(1, int(self.window - (now - hits[0])))
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "code": "rate_limited",
                        "message": "too many requests, slow down",
                    }
                },
                headers={"Retry-After": str(retry_after)},
            )

        hits.append(now)
        response = await call_next(request)
        remaining = max(0, self.max_requests - len(hits))
        response.headers["x-ratelimit-limit"] = str(self.max_requests)
        response.headers["x-ratelimit-remaining"] = str(remaining)
        return response

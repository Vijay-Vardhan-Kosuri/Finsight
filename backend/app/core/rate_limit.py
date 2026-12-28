"""In-memory sliding-window rate limiter middleware."""

from collections import defaultdict, deque
import time
from typing import Deque, Dict
from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window per-client-IP rate limiter."""

    def __init__(self, app, requests_per_minute: int = 240) -> None:
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        settings = get_settings()
        if settings.APP_ENV == "test" or request.url.path in ("/api/v1/health", "/docs", "/openapi.json"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window_start = now - 60.0

        bucket = self._hits[client_ip]
        while bucket and bucket[0] < window_start:
            bucket.popleft()

        if len(bucket) >= self.requests_per_minute:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many requests. Please try again shortly.",
                        "details": {"limit_per_minute": self.requests_per_minute},
                    }
                },
            )

        bucket.append(now)
        return await call_next(request)

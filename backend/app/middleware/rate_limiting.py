"""FastAPI rate limiting middleware.

Enforces rolling-window request rate limits per validated user.
Includes explicit architectural notes mapping a Redis sliding window migration path.
"""

import time
from collections import deque
from typing import Callable, Dict

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Enforces request limits per user using a rolling-window deque buffer.

    Known limitation — in-memory counters reset on restart and do not support multi-instance
    deployments. Redis sliding window migration path documented in Phase 2.

    Enforces Single Responsibility: manages rolling traffic limits and retry-after header calculations.
    """

    def __init__(self, app: object) -> None:
        """Initialise rate limiting and allocate user buffers."""
        super().__init__(app)  # type: ignore[arg-type]
        # In-memory dictionary tracking: user_id -> deque of Unix timestamps
        self.user_buffers: Dict[str, deque[float]] = {}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Intercept the request, checking if the user has exceeded their rolling limit."""
        path = request.url.path

        # Skip rate-limiting entirely for public health check and metrics endpoints
        if path == "/health" or path == "/api/v1/metrics":
            return await call_next(request)

        # Retrieve user_id injected by the upstream JWT authentication middleware
        # If missing (due to auth bypasses or skipped perimeter), skip rate limiting
        user_id = getattr(request.state, "user_id", None)
        if not user_id:
            return await call_next(request)

        settings = get_settings()
        limit = settings.rate_limit_requests_per_minute
        now = time.time()

        user_timestamps = self.user_buffers.setdefault(user_id, deque())

        # Clean up stale timestamps older than 60 seconds (1 minute window)
        while user_timestamps and now - user_timestamps[0] > 60.0:
            user_timestamps.popleft()

        # Enforce rate limit threshold
        if len(user_timestamps) >= limit:
            # Calculate remaining seconds until the oldest request slides out of the window
            oldest_request = user_timestamps[0]
            retry_after = int(max(1.0, 60.0 - (now - oldest_request)))

            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests. Please slow down.",
                    "limit": limit,
                    "retry_after": retry_after,
                },
                headers={"Retry-After": str(retry_after)},
            )

        # Log active request timestamp and proceed
        user_timestamps.append(now)
        return await call_next(request)

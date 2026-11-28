"""Public-deployment protections: rate limiting and security headers.

All of it is driven by environment variables so the local application keeps
its current behaviour (rate limiting is off unless RATE_LIMIT_PER_MIN is set).
"""

import os
import re
import time
from collections import OrderedDict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

# Routes that trigger heavier work or external requests get a stricter budget.
EXPENSIVE = re.compile(
    r"^/api/(covers/|recommendations/for-profile$|books/[^/]+/similar$)")

CSP = (
    "default-src 'self'; "
    "img-src 'self' data: https:; "
    "style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; base-uri 'self'; form-action 'self'; "
    "frame-ancestors 'none'"
)


def is_production() -> bool:
    return os.getenv("BOOKWISE_ENV", "").lower() == "production"


class RateLimiter:
    """Sliding-window limiter, in memory, bounded number of tracked clients."""

    def __init__(self, limit: int, window: float = 60.0, max_clients: int = 20000):
        self.limit, self.window, self.max_clients = limit, window, max_clients
        self._hits: OrderedDict[str, deque] = OrderedDict()

    def check(self, key: str) -> float:
        """Return 0 if allowed, otherwise the seconds to wait."""
        now = time.monotonic()
        hits = self._hits.get(key)
        if hits is None:
            hits = self._hits[key] = deque()
            while len(self._hits) > self.max_clients:
                self._hits.popitem(last=False)
        else:
            self._hits.move_to_end(key)
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            return max(1.0, self.window - (now - hits[0]))
        hits.append(now)
        return 0.0


def client_ip(request: Request) -> str:
    """Client address; behind a trusted proxy use the address the proxy added
    (last X-Forwarded-For entry, which a visitor cannot forge)."""
    if os.getenv("TRUST_PROXY") == "1":
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


def install(app) -> None:
    general = int(os.getenv("RATE_LIMIT_PER_MIN", "0") or 0)
    expensive = int(os.getenv("RATE_LIMIT_EXPENSIVE_PER_MIN", "0") or 0) or (
        max(1, general // 4) if general else 0)
    limiters = {
        "general": RateLimiter(general) if general else None,
        "expensive": RateLimiter(expensive) if expensive else None,
    }
    production = is_production()
    max_body = int(os.getenv("MAX_BODY_BYTES", "262144") or 262144)

    @app.middleware("http")
    async def protect(request: Request, call_next):
        path = request.url.path
        if request.method in ("POST", "PUT", "PATCH"):
            length = request.headers.get("content-length")
            if length is None and "chunked" in request.headers.get(
                    "transfer-encoding", "").lower():
                return JSONResponse(status_code=411,
                                    content={"detail": "Length required"})
            if length is not None and (not length.isdigit()
                                       or int(length) > max_body):
                return JSONResponse(status_code=413,
                                    content={"detail": "Request too large"})
        if path.startswith("/api/") and path != "/api/health":
            bucket = "expensive" if EXPENSIVE.match(path) else "general"
            limiter = limiters[bucket]
            if limiter is not None:
                wait = limiter.check(f"{bucket}:{client_ip(request)}")
                if wait:
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Too many requests"},
                        headers={"Retry-After": str(int(wait))})

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if production:
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Permissions-Policy"] = (
                "camera=(), microphone=(), geolocation=()")
            if "text/html" in response.headers.get("content-type", ""):
                response.headers["Content-Security-Policy"] = CSP
                response.headers["Cache-Control"] = "no-cache"
            elif path.startswith("/assets/"):
                response.headers["Cache-Control"] = (
                    "public, max-age=31536000, immutable")
        return response

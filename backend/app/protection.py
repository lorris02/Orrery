import logging
from collections import Counter
from collections.abc import Awaitable, Callable
from time import monotonic

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.visitors import visitor_address

logger = logging.getLogger(__name__)

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
DOCS_PATHS = {"/docs", "/redoc"}
REQUESTS_PER_MINUTE = 300

HEADERS = {
    "Strict-Transport-Security": "max-age=31536000",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}
CONTENT_POLICY = "default-src 'none'; frame-ancestors 'none'"


class RequestCounter:
    """Counts in memory, because the free Redis plan limits commands and there is one server."""

    def __init__(self) -> None:
        self._minute = 0
        self._counts: Counter[str] = Counter()

    def allow(self, visitor: str) -> bool:
        minute = int(monotonic() // 60)
        if minute != self._minute:
            self._minute = minute
            self._counts.clear()
        self._counts[visitor] += 1
        return self._counts[visitor] <= REQUESTS_PER_MINUTE


requests = RequestCounter()


def _refuse(request: Request) -> Response | None:
    visitor = visitor_address(request)
    if visitor and not requests.allow(visitor):
        return JSONResponse(
            {"detail": "Too many requests, try again in a minute"},
            status.HTTP_429_TOO_MANY_REQUESTS,
            {"Retry-After": "60"},
        )
    # Browsers always name the site a change comes from. Other programs send no such header.
    origin = request.headers.get("origin")
    if request.method not in SAFE_METHODS and origin not in (None, settings.frontend_url):
        return JSONResponse(
            {"detail": "This request came from another site"}, status.HTTP_403_FORBIDDEN
        )
    return None


async def _answer(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    try:
        return await call_next(request)
    except Exception:
        # Left alone, a crash skips the CORS header and looks like a lost connection to the site.
        logger.exception("A request crashed")
        return JSONResponse(
            {"detail": "Something went wrong"}, status.HTTP_500_INTERNAL_SERVER_ERROR
        )


async def protect(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = _refuse(request) or await _answer(request, call_next)
    response.headers.update(HEADERS)
    if request.url.path not in DOCS_PATHS:
        response.headers["Content-Security-Policy"] = CONTENT_POLICY
    return response

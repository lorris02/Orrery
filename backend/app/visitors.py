import logging
from collections.abc import Callable
from ipaddress import ip_address, ip_network

from fastapi import HTTPException, Request, status

from app.config import settings
from app.ratelimit import WINDOW_SECONDS, allow_attempt

logger = logging.getLogger(__name__)

HOUR = 60 * 60


def limit_visitor(name: str, limit: int, window: int = WINDOW_SECONDS) -> Callable[[Request], None]:
    def check(request: Request) -> None:
        visitor = visitor_address(request)
        if visitor is None:
            logger.warning("Visitor limits are off: the request has no usable address")
        elif not allow_attempt(f"visitor:{name}:{visitor}", limit, window):
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS, "Too many requests, try again later"
            )

    return check


def visitor_address(request: Request) -> str | None:
    if settings.client_ip_header:
        address = request.headers.get(settings.client_ip_header, "")
    else:
        address = request.client.host if request.client else ""
    try:
        parsed = ip_address(address)
    except ValueError:
        # Falling back to the proxy's own address would make all visitors share one limit.
        return None
    # One home usually gets a whole /64 of IPv6 addresses.
    return str(ip_network(f"{parsed}/64", strict=False)) if parsed.version == 6 else str(parsed)

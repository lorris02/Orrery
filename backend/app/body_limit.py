from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# The longest real request is a login or a settings change, far below this.
MAX_BODY_BYTES = 64 * 1024


class BodyLimit:
    """Refuses large requests before they fill the memory of the small server."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        length = Headers(scope=scope).get("content-length", "0")
        too_large = length.isdigit() and int(length) > MAX_BODY_BYTES
        # The length can be missing or wrong, so the parts are counted as well.
        parts: list[Message] = []
        size = 0
        more = not too_large
        while more:
            message = await receive()
            parts.append(message)
            size += len(message.get("body", b""))
            too_large = size > MAX_BODY_BYTES
            more = message.get("more_body", False) and not too_large
        if too_large:
            await JSONResponse({"detail": "The request is too large"}, 413)(scope, receive, send)
            return

        async def replay() -> Message:
            return parts.pop(0) if parts else await receive()

        await self.app(scope, replay, send)

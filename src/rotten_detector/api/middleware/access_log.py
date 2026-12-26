import logging
import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from rotten_detector.api.context import get_request_id
from rotten_detector.api.metrics import registry

logger = logging.getLogger("rotten_detector")


class AccessLogMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = time.perf_counter()
        status_code = 500

        async def send_with_status(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
            await send(message)

        try:
            await self.app(scope, receive, send_with_status)
        finally:
            client = scope.get("client")
            client_ip = client[0] if client else ""
            query = scope.get("query_string", b"")
            duration_ms = int((time.perf_counter() - started) * 1000)
            registry.record(scope.get("path", ""), duration_ms)
            logger.info(
                "request",
                extra={
                    "request_id": get_request_id(),
                    "method": scope.get("method", ""),
                    "path": scope.get("path", ""),
                    "query": query.decode("latin-1"),
                    "status_code": status_code,
                    "duration_ms": duration_ms,
                    "client_ip": client_ip,
                },
            )

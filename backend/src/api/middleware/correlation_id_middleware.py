import uuid

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from core.logging import correlation_id_var


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Propagates X-Correlation-Id end-to-end: APIM sets it at the edge (see
    apim.bicep policy), this middleware binds it to the logging context, and
    handlers stamp it onto every audit event and published domain event —
    giving one traceable thread from browser click to Cosmos audit record."""

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get("X-Correlation-Id", str(uuid.uuid4()))
        token = correlation_id_var.set(correlation_id)
        try:
            response = await call_next(request)
        finally:
            correlation_id_var.reset(token)
        response.headers["X-Correlation-Id"] = correlation_id
        return response

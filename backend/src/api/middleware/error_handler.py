from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core.exceptions import (
    ComplianceGateError,
    EntityNotFoundError,
    UnauthorizedActionError,
    ValidationFailedError,
    WorkflowStateError,
)
from core.logging import get_logger

logger = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(EntityNotFoundError)
    async def _not_found(_request: Request, exc: EntityNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"error": "not_found", "detail": str(exc)})

    @app.exception_handler(ValidationFailedError)
    async def _validation(_request: Request, exc: ValidationFailedError) -> JSONResponse:
        return JSONResponse(
            status_code=422, content={"error": "validation_failed", "detail": str(exc), "field": exc.field}
        )

    @app.exception_handler(WorkflowStateError)
    async def _workflow_state(_request: Request, exc: WorkflowStateError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"error": "invalid_workflow_state", "detail": str(exc)})

    @app.exception_handler(ComplianceGateError)
    async def _compliance_gate(_request: Request, exc: ComplianceGateError) -> JSONResponse:
        logger.warning("compliance_gate_blocked", detail=str(exc))
        return JSONResponse(status_code=409, content={"error": "compliance_gate_blocked", "detail": str(exc)})

    @app.exception_handler(UnauthorizedActionError)
    async def _unauthorized(_request: Request, exc: UnauthorizedActionError) -> JSONResponse:
        return JSONResponse(status_code=403, content={"error": "unauthorized", "detail": str(exc)})

    @app.exception_handler(Exception)
    async def _unhandled(_request: Request, exc: Exception) -> JSONResponse:
        logger.error("unhandled_exception", error=str(exc), exc_info=True)
        return JSONResponse(status_code=500, content={"error": "internal_server_error"})

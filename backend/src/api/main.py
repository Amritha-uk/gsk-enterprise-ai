"""FastAPI application entry point. Run with:
  uvicorn api.main:app --host 0.0.0.0 --port 8000
(see deployment Dockerfile / container-apps.bicep ingress targetPort 8000)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.dependencies.container import build_container
from api.middleware.correlation_id_middleware import CorrelationIdMiddleware
from api.middleware.error_handler import register_exception_handlers
from api.v1.routes import admin, audit, chat, documents, evaluation, health, reviews, workflows
from core.config import get_settings
from core.logging import configure_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.service_name, settings.applicationinsights_connection_string)
    logger.info("backend_starting", environment=settings.environment)

    container = build_container(settings)
    app.state.container = container
    try:
        yield
    finally:
        await container.close()
        logger.info("backend_shutdown_complete")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="GSK Enterprise AI Platform — Clinical Regulatory Intelligence API",
        version="0.1.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url=None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Correlation-Id"],
    )

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(documents.router, prefix=settings.api_v1_prefix)
    app.include_router(workflows.router, prefix=settings.api_v1_prefix)
    app.include_router(reviews.router, prefix=settings.api_v1_prefix)
    app.include_router(chat.router, prefix=settings.api_v1_prefix)
    app.include_router(evaluation.router, prefix=settings.api_v1_prefix)
    app.include_router(admin.router, prefix=settings.api_v1_prefix)
    app.include_router(audit.router, prefix=settings.api_v1_prefix)

    return app


app = create_app()

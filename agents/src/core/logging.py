"""Structured logging for the agents worker — mirrors backend/src/core/logging.py
so log lines from both services share the same JSON shape and correlation_id
field in Application Insights / Log Analytics."""

import contextvars
import logging
import sys

import structlog
from azure.monitor.opentelemetry import configure_azure_monitor

correlation_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "correlation_id", default=None
)


def _add_correlation_id(_logger: object, _method_name: str, event_dict: dict) -> dict:
    correlation_id = correlation_id_var.get()
    if correlation_id:
        event_dict["correlation_id"] = correlation_id
    return event_dict


def configure_logging(service_name: str, applicationinsights_connection_string: str | None) -> None:
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=logging.INFO)

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            _add_correlation_id,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    if applicationinsights_connection_string:
        configure_azure_monitor(
            connection_string=applicationinsights_connection_string, service_name=service_name
        )


def get_logger(name: str) -> structlog.BoundLogger:
    return structlog.get_logger(name)

"""Domain-level exceptions. API layer maps these to HTTP responses in
api/middleware/error_handler.py — the domain never imports FastAPI."""


class DomainError(Exception):
    """Base class for all domain/application errors."""


class EntityNotFoundError(DomainError):
    def __init__(self, entity: str, entity_id: str) -> None:
        self.entity = entity
        self.entity_id = entity_id
        super().__init__(f"{entity} '{entity_id}' not found")


class ValidationFailedError(DomainError):
    def __init__(self, message: str, field: str | None = None) -> None:
        self.field = field
        super().__init__(message)


class WorkflowStateError(DomainError):
    """Raised when a workflow transition is attempted from an invalid state,
    e.g. attempting to publish a document that has not passed Human Approval."""


class ComplianceGateError(DomainError):
    """Raised when a GxP/21 CFR Part 11 compliance gate blocks an action —
    e.g. publish attempted without a recorded human approval audit event."""


class UnauthorizedActionError(DomainError):
    """Raised when the authenticated principal lacks the role/permission
    required for the requested action (distinct from authentication failure,
    which is rejected at the API Management / JWT validation layer)."""

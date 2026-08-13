"""Domain events raised by aggregates and published to Service Bus / Event
Grid by the application layer (see application/interfaces/message_publisher.py).
Kept as plain dataclasses so the domain has zero infrastructure dependencies."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class DomainEvent:
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: str | None = None


@dataclass(frozen=True)
class DocumentIngestedEvent(DomainEvent):
    document_id: str = ""
    source_blob_uri: str = ""


@dataclass(frozen=True)
class WorkflowTriggeredEvent(DomainEvent):
    workflow_id: str = ""
    document_id: str = ""


@dataclass(frozen=True)
class WorkflowStageAdvancedEvent(DomainEvent):
    workflow_id: str = ""
    from_stage: str = ""
    to_stage: str = ""


@dataclass(frozen=True)
class HumanReviewRequiredEvent(DomainEvent):
    workflow_id: str = ""
    risk_level: str = ""
    required_approval_count: int = 1


@dataclass(frozen=True)
class HumanApprovalGrantedEvent(DomainEvent):
    workflow_id: str = ""
    reviewer_user_id: str = ""


@dataclass(frozen=True)
class DocumentPublishedEvent(DomainEvent):
    workflow_id: str = ""
    document_id: str = ""


@dataclass(frozen=True)
class WorkflowRejectedEvent(DomainEvent):
    workflow_id: str = ""
    reason: str = ""

"""AuditEvent — immutable audit trail record. Every state-changing action in
the platform emits one of these to Cosmos DB `audit-events` (7-year TTL) to
satisfy 21 CFR Part 11 electronic-record requirements: who, what, when, and
the before/after state."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4


class AuditAction(StrEnum):
    DOCUMENT_UPLOADED = "document_uploaded"
    WORKFLOW_STARTED = "workflow_started"
    AGENT_STEP_COMPLETED = "agent_step_completed"
    COMPLIANCE_CHECK_PERFORMED = "compliance_check_performed"
    RISK_ASSESSED = "risk_assessed"
    REVIEW_ASSIGNED = "review_assigned"
    HUMAN_APPROVAL_GRANTED = "human_approval_granted"
    WORKFLOW_REJECTED = "workflow_rejected"
    DOCUMENT_PUBLISHED = "document_published"
    ACCESS_DENIED = "access_denied"


@dataclass(frozen=True)
class AuditEvent:
    event_id: str = field(default_factory=lambda: str(uuid4()))
    entity_id: str = ""  # partition key — document_id or workflow_id
    action: AuditAction = AuditAction.DOCUMENT_UPLOADED
    actor_id: str = ""  # Entra ID object ID of user, or "system:<agent-name>"
    actor_type: str = "user"  # "user" | "agent" | "system"
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    before_state: dict[str, Any] | None = None
    after_state: dict[str, Any] | None = None
    correlation_id: str | None = None
    ip_address: str | None = None

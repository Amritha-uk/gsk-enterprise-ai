from dataclasses import dataclass


@dataclass(frozen=True)
class RecordHumanApprovalCommand:
    workflow_id: str
    reviewer_user_id: str
    comments: str = ""
    correlation_id: str | None = None


@dataclass(frozen=True)
class RejectWorkflowCommand:
    workflow_id: str
    reviewer_user_id: str
    reason: str
    correlation_id: str | None = None


@dataclass(frozen=True)
class PublishDocumentCommand:
    workflow_id: str
    actor_id: str
    correlation_id: str | None = None

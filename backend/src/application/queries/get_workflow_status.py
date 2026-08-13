from dataclasses import dataclass


@dataclass(frozen=True)
class GetWorkflowStatusQuery:
    workflow_id: str


@dataclass(frozen=True)
class ListPendingReviewsQuery:
    limit: int = 50


@dataclass(frozen=True)
class GetAuditTrailQuery:
    entity_id: str
    limit: int = 100

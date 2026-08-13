from enum import StrEnum


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

    @property
    def requires_dual_human_approval(self) -> bool:
        """High/critical risk regulatory outputs require two independent
        human reviewers before publish, per GxP dual-control expectations."""
        return self in {RiskLevel.HIGH, RiskLevel.CRITICAL}


class DocumentStatus(StrEnum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    IN_WORKFLOW = "in_workflow"
    AWAITING_REVIEW = "awaiting_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    PUBLISHED = "published"
    QUARANTINED = "quarantined"

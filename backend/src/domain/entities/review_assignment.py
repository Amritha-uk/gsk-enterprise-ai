"""ReviewAssignment — tracks which human reviewer(s) a workflow is routed to
for Human Approval, backing the Reviewer Portal screen."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from uuid import uuid4


class ReviewDecision(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"


@dataclass
class ReviewAssignment:
    assignment_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    reviewer_user_id: str = ""
    assigned_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    due_at: datetime | None = None
    decision: ReviewDecision = ReviewDecision.PENDING
    decided_at: datetime | None = None
    comments: str = ""

    def decide(self, decision: ReviewDecision, comments: str = "") -> None:
        self.decision = decision
        self.comments = comments
        self.decided_at = datetime.now(timezone.utc)

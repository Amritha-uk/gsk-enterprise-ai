from dataclasses import dataclass


@dataclass(frozen=True)
class ReviewAssignmentDto:
    assignment_id: str
    workflow_id: str
    reviewer_user_id: str
    assigned_at: str
    due_at: str | None
    decision: str
    decided_at: str | None
    comments: str

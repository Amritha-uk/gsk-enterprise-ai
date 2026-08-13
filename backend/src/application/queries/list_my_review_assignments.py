from dataclasses import dataclass


@dataclass(frozen=True)
class ListMyReviewAssignmentsQuery:
    reviewer_user_id: str

from application.dtos.review_assignment_dto import ReviewAssignmentDto
from application.queries.list_my_review_assignments import ListMyReviewAssignmentsQuery
from domain.repositories.review_assignment_repository import ReviewAssignmentRepository


class ListMyReviewAssignmentsHandler:
    def __init__(self, review_assignment_repository: ReviewAssignmentRepository) -> None:
        self._assignments = review_assignment_repository

    async def handle(self, query: ListMyReviewAssignmentsQuery) -> list[ReviewAssignmentDto]:
        assignments = await self._assignments.list_for_reviewer(query.reviewer_user_id)
        return [
            ReviewAssignmentDto(
                assignment_id=a.assignment_id,
                workflow_id=a.workflow_id,
                reviewer_user_id=a.reviewer_user_id,
                assigned_at=a.assigned_at.isoformat(),
                due_at=a.due_at.isoformat() if a.due_at else None,
                decision=a.decision.value,
                decided_at=a.decided_at.isoformat() if a.decided_at else None,
                comments=a.comments,
            )
            for a in assignments
        ]

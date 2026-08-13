from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from domain.entities.review_assignment import ReviewAssignment, ReviewDecision
from domain.repositories.review_assignment_repository import ReviewAssignmentRepository
from infrastructure.persistence.postgres.models import ReviewAssignmentModel


def _to_entity(model: ReviewAssignmentModel) -> ReviewAssignment:
    return ReviewAssignment(
        assignment_id=model.assignment_id,
        workflow_id=model.workflow_id,
        reviewer_user_id=model.reviewer_user_id,
        assigned_at=model.assigned_at,
        due_at=model.due_at,
        decision=ReviewDecision(model.decision),
        decided_at=model.decided_at,
        comments=model.comments,
    )


class PostgresReviewAssignmentRepository(ReviewAssignmentRepository):
    def __init__(self, session_factory: async_sessionmaker) -> None:
        self._session_factory = session_factory

    async def save(self, assignment: ReviewAssignment) -> None:
        async with self._session_factory() as session:
            model = await session.get(ReviewAssignmentModel, assignment.assignment_id)
            if model is None:
                model = ReviewAssignmentModel(assignment_id=assignment.assignment_id)
                session.add(model)
            model.workflow_id = assignment.workflow_id
            model.reviewer_user_id = assignment.reviewer_user_id
            model.assigned_at = assignment.assigned_at
            model.due_at = assignment.due_at
            model.decision = assignment.decision.value
            model.decided_at = assignment.decided_at
            model.comments = assignment.comments
            await session.commit()

    async def get(self, assignment_id: str) -> ReviewAssignment | None:
        async with self._session_factory() as session:
            model = await session.get(ReviewAssignmentModel, assignment_id)
            return _to_entity(model) if model else None

    async def list_for_reviewer(self, reviewer_user_id: str) -> list[ReviewAssignment]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(ReviewAssignmentModel).where(
                    ReviewAssignmentModel.reviewer_user_id == reviewer_user_id
                )
            )
            return [_to_entity(m) for m in result.scalars().all()]

    async def list_for_workflow(self, workflow_id: str) -> list[ReviewAssignment]:
        async with self._session_factory() as session:
            result = await session.execute(
                select(ReviewAssignmentModel).where(ReviewAssignmentModel.workflow_id == workflow_id)
            )
            return [_to_entity(m) for m in result.scalars().all()]

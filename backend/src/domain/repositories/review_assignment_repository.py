from abc import ABC, abstractmethod

from domain.entities.review_assignment import ReviewAssignment


class ReviewAssignmentRepository(ABC):
    """Backed by PostgreSQL Flexible Server (relational store) — reviewer
    assignments are queried/joined against user & role tables far more often
    than they're read as standalone documents, which is why this lives in
    Postgres rather than Cosmos DB (see docs/data-model/why-two-databases.md)."""

    @abstractmethod
    async def save(self, assignment: ReviewAssignment) -> None: ...

    @abstractmethod
    async def get(self, assignment_id: str) -> ReviewAssignment | None: ...

    @abstractmethod
    async def list_for_reviewer(self, reviewer_user_id: str) -> list[ReviewAssignment]: ...

    @abstractmethod
    async def list_for_workflow(self, workflow_id: str) -> list[ReviewAssignment]: ...

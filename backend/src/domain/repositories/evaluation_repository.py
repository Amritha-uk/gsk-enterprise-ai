from abc import ABC, abstractmethod

from domain.entities.evaluation_run import EvaluationRun


class EvaluationRepository(ABC):
    @abstractmethod
    async def save(self, run: EvaluationRun) -> None: ...

    @abstractmethod
    async def list_recent(self, suite_name: str | None = None, limit: int = 20) -> list[EvaluationRun]: ...

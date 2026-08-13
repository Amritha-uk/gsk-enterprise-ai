from abc import ABC, abstractmethod

from domain.entities.agent_step import AgentStep
from domain.entities.workflow_execution import WorkflowExecution


class WorkflowRepository(ABC):
    @abstractmethod
    async def get(self, workflow_id: str) -> WorkflowExecution | None: ...

    @abstractmethod
    async def save(self, workflow: WorkflowExecution) -> None: ...

    @abstractmethod
    async def list_pending_human_approval(self, limit: int = 50) -> list[WorkflowExecution]: ...

    @abstractmethod
    async def append_agent_step(self, step: AgentStep) -> None: ...

    @abstractmethod
    async def list_agent_steps(self, workflow_id: str) -> list[AgentStep]: ...

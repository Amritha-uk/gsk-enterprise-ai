"""AgentStep — a single node execution within a workflow run. Persisted to
Cosmos DB `agent-executions` container; feeds the Agent Execution Timeline
screen and the audit trail."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from domain.value_objects.workflow_stage import WorkflowStage


@dataclass
class AgentStep:
    step_id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    stage: WorkflowStage = WorkflowStage.SUBMITTED
    agent_name: str = ""
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    input_summary: str = ""
    output_summary: str = ""
    model_deployment_used: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    succeeded: bool | None = None
    error_message: str | None = None

    def complete(self, output_summary: str, succeeded: bool, error_message: str | None = None) -> None:
        self.completed_at = datetime.now(timezone.utc)
        self.output_summary = output_summary
        self.succeeded = succeeded
        self.error_message = error_message

    @property
    def duration_ms(self) -> float | None:
        if self.completed_at is None:
            return None
        return (self.completed_at - self.started_at).total_seconds() * 1000

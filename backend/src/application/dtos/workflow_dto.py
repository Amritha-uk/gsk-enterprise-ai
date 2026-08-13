from dataclasses import dataclass, field


@dataclass(frozen=True)
class AgentStepDto:
    step_id: str
    stage: str
    agent_name: str
    started_at: str
    completed_at: str | None
    succeeded: bool | None
    output_summary: str
    duration_ms: float | None


@dataclass(frozen=True)
class WorkflowStatusDto:
    workflow_id: str
    document_id: str
    current_stage: str
    risk_level: str | None
    started_at: str
    updated_at: str
    completed_at: str | None
    human_approvals_count: int
    required_approval_count: int
    steps: list[AgentStepDto] = field(default_factory=list)

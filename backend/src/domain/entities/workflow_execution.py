"""WorkflowExecution — the aggregate root for one document's traversal of the
agent pipeline (Supervisor -> ... -> Publish). Enforces the invariant that a
document cannot be published without a recorded Human Approval event, which
is the platform's core GxP / 21 CFR Part 11 compliance guarantee."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from core.exceptions import ComplianceGateError, WorkflowStateError
from domain.value_objects.risk_level import RiskLevel
from domain.value_objects.workflow_stage import PIPELINE_ORDER, WorkflowStage


@dataclass
class WorkflowExecution:
    workflow_id: str = field(default_factory=lambda: str(uuid4()))
    document_id: str = ""
    thread_id: str = field(default_factory=lambda: str(uuid4()))  # LangGraph checkpointer thread
    current_stage: WorkflowStage = WorkflowStage.SUBMITTED
    risk_level: RiskLevel | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    human_approvals: list[str] = field(default_factory=list)  # reviewer user IDs
    rejection_reason: str | None = None
    stage_history: list[WorkflowStage] = field(default_factory=lambda: [WorkflowStage.SUBMITTED])

    def advance_to(self, next_stage: WorkflowStage) -> None:
        if self.current_stage.is_terminal:
            raise WorkflowStateError(
                f"Workflow {self.workflow_id} already terminal at {self.current_stage}"
            )
        self.current_stage = next_stage
        self.stage_history.append(next_stage)
        self.updated_at = datetime.now(timezone.utc)
        if next_stage.is_terminal:
            self.completed_at = self.updated_at

    def record_human_approval(self, reviewer_user_id: str) -> None:
        if self.current_stage != WorkflowStage.HUMAN_APPROVAL_PENDING:
            raise WorkflowStateError(
                f"Cannot record approval outside HUMAN_APPROVAL_PENDING (current={self.current_stage})"
            )
        if reviewer_user_id not in self.human_approvals:
            self.human_approvals.append(reviewer_user_id)

    def reject(self, reason: str) -> None:
        self.rejection_reason = reason
        self.advance_to(WorkflowStage.REJECTED)

    def required_approval_count(self) -> int:
        return 2 if self.risk_level is not None and self.risk_level.requires_dual_human_approval else 1

    def publish(self) -> None:
        """Transition to PUBLISHED. Raises ComplianceGateError if the
        mandatory human-approval gate has not been satisfied — this is the
        single most important invariant in the whole platform."""
        if len(self.human_approvals) < self.required_approval_count():
            raise ComplianceGateError(
                f"Workflow {self.workflow_id} requires "
                f"{self.required_approval_count()} human approval(s), "
                f"has {len(self.human_approvals)}. Publish blocked."
            )
        self.advance_to(WorkflowStage.PUBLISHED)

    def next_pipeline_stage(self) -> WorkflowStage | None:
        try:
            idx = PIPELINE_ORDER.index(self.current_stage)
        except ValueError:
            return None
        if idx + 1 >= len(PIPELINE_ORDER):
            return None
        return PIPELINE_ORDER[idx + 1]

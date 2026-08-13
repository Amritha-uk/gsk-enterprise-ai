"""The fixed agent pipeline stage sequence, per the platform master spec:

User -> Supervisor -> Planner -> Conditional Router -> Retrieval Agent ->
Drafting Agent -> Verification Agent -> Compliance Agent -> Risk Assessment
Agent -> Reviewer Preparation -> Human Approval -> Publish
"""

from enum import StrEnum


class WorkflowStage(StrEnum):
    SUBMITTED = "submitted"
    SUPERVISOR = "supervisor"
    PLANNER = "planner"
    ROUTING = "routing"
    RETRIEVAL = "retrieval"
    DRAFTING = "drafting"
    VERIFICATION = "verification"
    COMPLIANCE = "compliance"
    RISK_ASSESSMENT = "risk_assessment"
    REVIEWER_PREPARATION = "reviewer_preparation"
    HUMAN_APPROVAL_PENDING = "human_approval_pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    PUBLISHED = "published"
    FAILED = "failed"

    @property
    def is_terminal(self) -> bool:
        return self in {WorkflowStage.PUBLISHED, WorkflowStage.REJECTED, WorkflowStage.FAILED}

    @property
    def requires_human_action(self) -> bool:
        return self == WorkflowStage.HUMAN_APPROVAL_PENDING


# Ordered pipeline used by the LangGraph Conditional Router to determine the
# next node. Kept here (not in agents/) so the API layer can render workflow
# progress without importing the agents package.
PIPELINE_ORDER: list[WorkflowStage] = [
    WorkflowStage.SUBMITTED,
    WorkflowStage.SUPERVISOR,
    WorkflowStage.PLANNER,
    WorkflowStage.ROUTING,
    WorkflowStage.RETRIEVAL,
    WorkflowStage.DRAFTING,
    WorkflowStage.VERIFICATION,
    WorkflowStage.COMPLIANCE,
    WorkflowStage.RISK_ASSESSMENT,
    WorkflowStage.REVIEWER_PREPARATION,
    WorkflowStage.HUMAN_APPROVAL_PENDING,
    WorkflowStage.PUBLISHED,
]

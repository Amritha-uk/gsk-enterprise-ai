"""Unit tests for the platform's single most important invariant: a
WorkflowExecution cannot reach PUBLISHED without the required number of
recorded human approvals — see domain/entities/workflow_execution.py."""

import pytest

from core.exceptions import ComplianceGateError, WorkflowStateError
from domain.entities.workflow_execution import WorkflowExecution
from domain.value_objects.risk_level import RiskLevel
from domain.value_objects.workflow_stage import WorkflowStage


def _workflow_at_human_approval_pending(risk_level: RiskLevel | None = None) -> WorkflowExecution:
    workflow = WorkflowExecution(document_id="doc-1", risk_level=risk_level)
    for stage in [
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
    ]:
        workflow.advance_to(stage)
    return workflow


def test_publish_blocked_without_any_approval():
    workflow = _workflow_at_human_approval_pending(risk_level=RiskLevel.LOW)
    with pytest.raises(ComplianceGateError):
        workflow.publish()
    assert workflow.current_stage == WorkflowStage.HUMAN_APPROVAL_PENDING


def test_publish_succeeds_with_single_approval_for_low_risk():
    workflow = _workflow_at_human_approval_pending(risk_level=RiskLevel.LOW)
    workflow.record_human_approval("reviewer-1")
    workflow.publish()
    assert workflow.current_stage == WorkflowStage.PUBLISHED
    assert workflow.completed_at is not None


@pytest.mark.parametrize("risk_level", [RiskLevel.HIGH, RiskLevel.CRITICAL])
def test_high_and_critical_risk_require_dual_approval(risk_level):
    workflow = _workflow_at_human_approval_pending(risk_level=risk_level)
    workflow.record_human_approval("reviewer-1")
    with pytest.raises(ComplianceGateError):
        workflow.publish()

    workflow.record_human_approval("reviewer-2")
    workflow.publish()
    assert workflow.current_stage == WorkflowStage.PUBLISHED


def test_duplicate_approval_from_same_reviewer_does_not_count_twice():
    workflow = _workflow_at_human_approval_pending(risk_level=RiskLevel.HIGH)
    workflow.record_human_approval("reviewer-1")
    workflow.record_human_approval("reviewer-1")
    with pytest.raises(ComplianceGateError):
        workflow.publish()


def test_cannot_advance_past_terminal_state():
    workflow = _workflow_at_human_approval_pending(risk_level=RiskLevel.LOW)
    workflow.record_human_approval("reviewer-1")
    workflow.publish()
    with pytest.raises(WorkflowStateError):
        workflow.advance_to(WorkflowStage.REJECTED)


def test_reject_sets_reason_and_terminal_stage():
    workflow = _workflow_at_human_approval_pending()
    workflow.reject("Missing evidence for efficacy claim")
    assert workflow.current_stage == WorkflowStage.REJECTED
    assert workflow.rejection_reason == "Missing evidence for efficacy claim"
    assert workflow.current_stage.is_terminal

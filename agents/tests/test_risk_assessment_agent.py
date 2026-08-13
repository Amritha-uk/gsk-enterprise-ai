import json

import pytest

from nodes.risk_assessment_agent import RiskAssessmentAgentNode

from .fakes import FakeChatModel


@pytest.mark.asyncio
async def test_risk_level_forced_to_high_when_compliance_failed_but_model_said_low():
    fake_model = FakeChatModel([json.dumps({"risk_level": "low", "rationale": "looks fine"})])
    node = RiskAssessmentAgentNode(fake_model)

    result = await node(
        {
            "workflow_id": "wf-1",
            "compliance_passed": False,
            "compliance_findings": [{"rule": "no_unapproved_claims", "passed": False, "detail": "x"}],
            "draft_content": "Some draft content.",
        }
    )

    assert result["risk_level"] == "high"
    assert "escalated" in result["risk_rationale"]
    assert result["current_stage"] == "reviewer_preparation"


@pytest.mark.asyncio
async def test_unparseable_model_output_fails_to_critical():
    fake_model = FakeChatModel(["not valid json at all"])
    node = RiskAssessmentAgentNode(fake_model)

    result = await node(
        {"workflow_id": "wf-2", "compliance_passed": True, "compliance_findings": [], "draft_content": "x"}
    )

    assert result["risk_level"] == "critical"


@pytest.mark.asyncio
async def test_valid_model_output_passes_through_when_compliance_passed():
    fake_model = FakeChatModel([json.dumps({"risk_level": "medium", "rationale": "moderate scope"})])
    node = RiskAssessmentAgentNode(fake_model)

    result = await node(
        {"workflow_id": "wf-3", "compliance_passed": True, "compliance_findings": [], "draft_content": "x"}
    )

    assert result["risk_level"] == "medium"
    assert result["risk_rationale"] == "moderate scope"

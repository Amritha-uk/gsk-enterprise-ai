import json

import pytest

from nodes.compliance_agent import ComplianceAgentNode
from nodes.supervisor import supervisor_node

from .fakes import FakeChatModel


@pytest.mark.asyncio
async def test_supervisor_rejects_empty_source_text():
    result = await supervisor_node({"workflow_id": "wf-1", "source_text": ""})
    assert result["current_stage"] == "failed"
    assert "error" in result


@pytest.mark.asyncio
async def test_supervisor_accepts_nonempty_source_text():
    result = await supervisor_node({"workflow_id": "wf-2", "source_text": "some content"})
    assert result["current_stage"] == "planner"


@pytest.mark.asyncio
async def test_compliance_agent_all_rules_pass():
    findings = [
        {"rule": "no_unapproved_claims", "passed": True, "detail": "ok"},
        {"rule": "cites_source_evidence", "passed": True, "detail": "ok"},
    ]
    fake_model = FakeChatModel([json.dumps(findings)])
    node = ComplianceAgentNode(fake_model, ["no_unapproved_claims", "cites_source_evidence"])

    result = await node({"workflow_id": "wf-3", "draft_content": "draft text"})

    assert result["compliance_passed"] is True
    assert result["current_stage"] == "risk_assessment"


@pytest.mark.asyncio
async def test_compliance_agent_fails_closed_on_unparseable_response():
    fake_model = FakeChatModel(["garbage, not json"])
    node = ComplianceAgentNode(fake_model, ["no_unapproved_claims"])

    result = await node({"workflow_id": "wf-4", "draft_content": "draft text"})

    assert result["compliance_passed"] is False
    assert all(f["passed"] is False for f in result["compliance_findings"])

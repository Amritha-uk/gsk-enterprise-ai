"""Compliance Agent — evaluates the draft against the platform's configured
GxP compliance rule set (agents/src/config.py `compliance_rules`). Every
finding is recorded, not just the pass/fail outcome, so the Compliance
Dashboard and audit trail can show *why* a document did or didn't pass."""

import json

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from core.logging import get_logger
from prompts.loader import load_prompt
from state.workflow_state import WorkflowGraphState

logger = get_logger(__name__)


class ComplianceAgentNode:
    def __init__(self, chat_model: BaseChatModel, compliance_rules: list[str]) -> None:
        self._chat_model = chat_model.bind(response_format={"type": "json_object"})
        self._rules = compliance_rules

    async def __call__(self, state: WorkflowGraphState) -> dict:
        user_prompt = f"RULES TO EVALUATE: {self._rules}\n\nDRAFT:\n{state['draft_content']}"
        response = await self._chat_model.ainvoke(
            [SystemMessage(content=load_prompt("compliance_agent")), HumanMessage(content=user_prompt)]
        )
        content = response.content if isinstance(response.content, str) else str(response.content)
        try:
            parsed = json.loads(content)
            findings = parsed if isinstance(parsed, list) else parsed.get("findings", [])
        except (json.JSONDecodeError, AttributeError):
            findings = [{"rule": r, "passed": False, "detail": "unparseable compliance response"} for r in self._rules]

        compliance_passed = all(f.get("passed", False) for f in findings)
        logger.info(
            "compliance_check_completed",
            workflow_id=state.get("workflow_id"),
            passed=compliance_passed,
            failed_rules=[f["rule"] for f in findings if not f.get("passed", False)],
        )
        return {
            "compliance_findings": findings,
            "compliance_passed": compliance_passed,
            "current_stage": "risk_assessment",
        }

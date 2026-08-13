"""Risk Assessment Agent — assigns a risk_level that drives how many human
approvals the backend's WorkflowExecution.required_approval_count() demands
(see backend/src/domain/entities/workflow_execution.py: high/critical risk
requires dual approval)."""

import json

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from core.logging import get_logger
from prompts.loader import load_prompt
from state.workflow_state import WorkflowGraphState

logger = get_logger(__name__)


class RiskAssessmentAgentNode:
    def __init__(self, chat_model: BaseChatModel) -> None:
        self._chat_model = chat_model.bind(response_format={"type": "json_object"})

    async def __call__(self, state: WorkflowGraphState) -> dict:
        user_prompt = (
            f"COMPLIANCE PASSED: {state.get('compliance_passed')}\n"
            f"COMPLIANCE FINDINGS: {state.get('compliance_findings')}\n\n"
            f"DRAFT:\n{state['draft_content']}"
        )
        response = await self._chat_model.ainvoke(
            [SystemMessage(content=load_prompt("risk_assessment_agent")), HumanMessage(content=user_prompt)]
        )
        content = response.content if isinstance(response.content, str) else str(response.content)
        try:
            result = json.loads(content)
            risk_level = result.get("risk_level", "high")
            rationale = result.get("rationale", "")
        except (json.JSONDecodeError, AttributeError):
            risk_level, rationale = "critical", "Risk agent output unparseable; failing to highest risk tier."

        if risk_level not in ("low", "medium", "high", "critical"):
            risk_level = "critical"

        # A failed compliance check always forces at least "high" risk,
        # regardless of what the model concluded — a hard-coded safety floor.
        if not state.get("compliance_passed", False) and risk_level in ("low", "medium"):
            risk_level = "high"
            rationale += " [escalated: compliance check failed]"

        logger.info("risk_assessment_completed", workflow_id=state.get("workflow_id"), risk_level=risk_level)
        return {
            "risk_level": risk_level,
            "risk_rationale": rationale,
            "current_stage": "reviewer_preparation",
        }

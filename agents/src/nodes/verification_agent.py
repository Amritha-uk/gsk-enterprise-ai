"""Verification Agent — an LLM-as-judge pass checking the draft for
unsupported claims, internal contradictions, and unresolved
"[NEEDS HUMAN INPUT]" markers before it proceeds to Compliance."""

import json
from typing import Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from core.logging import get_logger
from prompts.loader import load_prompt
from state.workflow_state import WorkflowGraphState

logger = get_logger(__name__)

MAX_DRAFT_ATTEMPTS = 2


class VerificationAgentNode:
    def __init__(self, chat_model: BaseChatModel) -> None:
        self._chat_model = chat_model.bind(response_format={"type": "json_object"})

    async def __call__(self, state: WorkflowGraphState) -> dict:
        evidence_ids = [c["document_id"] for c in state.get("retrieved_chunks", [])]
        user_prompt = (
            f"EVIDENCE DOCUMENT IDS: {evidence_ids}\n\nDRAFT:\n{state['draft_content']}"
        )
        response = await self._chat_model.ainvoke(
            [SystemMessage(content=load_prompt("verification_agent")), HumanMessage(content=user_prompt)]
        )
        content = response.content if isinstance(response.content, str) else str(response.content)
        try:
            result = json.loads(content)
            passed = bool(result.get("passed", False))
            notes = str(result.get("notes", ""))
        except (json.JSONDecodeError, AttributeError):
            passed, notes = False, "Verification agent returned unparseable output; failing closed."

        logger.info("verification_completed", workflow_id=state.get("workflow_id"), passed=passed)
        return {
            "verification_passed": passed,
            "verification_notes": notes,
            "current_stage": "compliance" if passed else "drafting",
        }


def route_after_verification(state: WorkflowGraphState) -> Literal["drafting", "compliance"]:
    """Bounded retry: a failed verification sends the draft back once for a
    self-correction pass; beyond MAX_DRAFT_ATTEMPTS it proceeds to Compliance
    regardless — the failure is recorded and surfaces to the human reviewer
    rather than looping forever."""
    if state.get("verification_passed", False):
        return "compliance"
    if state.get("draft_attempts", 0) >= MAX_DRAFT_ATTEMPTS:
        logger.warning(
            "verification_retry_budget_exhausted",
            workflow_id=state.get("workflow_id"),
            draft_attempts=state.get("draft_attempts"),
        )
        return "compliance"
    return "drafting"

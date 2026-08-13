"""Conditional Router — decides whether retrieval (RAG grounding) is needed
before drafting. Short/self-contained source documents skip straight to
Drafting; anything referencing external regulatory precedent goes through
Retrieval first. This is deliberately deterministic (not an LLM call) so
routing is fast, auditable, and reproducible."""

from typing import Literal

from core.logging import get_logger
from state.workflow_state import WorkflowGraphState

logger = get_logger(__name__)

_RETRIEVAL_TRIGGER_KEYWORDS = (
    "precedent",
    "prior submission",
    "reference",
    "cite",
    "cfr",
    "guidance",
    "prior approval",
)


async def router_node(state: WorkflowGraphState) -> dict:
    return {"current_stage": "retrieval"}


def route_after_router(state: WorkflowGraphState) -> Literal["retrieval", "drafting"]:
    text = (state.get("source_text") or "").lower()
    needs_retrieval = len(text) > 500 or any(keyword in text for keyword in _RETRIEVAL_TRIGGER_KEYWORDS)
    decision = "retrieval" if needs_retrieval else "drafting"
    logger.info("router_decision", workflow_id=state.get("workflow_id"), decision=decision)
    return decision

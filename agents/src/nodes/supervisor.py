"""Supervisor — entry node. Validates the incoming state is well-formed
before committing compute to the rest of the pipeline, and is the single
place that would enforce per-tenant rate limits / kill-switches in future."""

from core.logging import get_logger
from state.workflow_state import WorkflowGraphState

logger = get_logger(__name__)


async def supervisor_node(state: WorkflowGraphState) -> dict:
    if not state.get("source_text"):
        logger.warning("supervisor_rejected_empty_source", workflow_id=state.get("workflow_id"))
        return {"current_stage": "failed", "error": "No source text available for processing"}

    logger.info("supervisor_accepted", workflow_id=state.get("workflow_id"))
    return {"current_stage": "planner"}

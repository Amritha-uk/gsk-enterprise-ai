"""Reviewer Preparation — the last automated node. Produces a concise
human-readable summary for the Reviewer Portal (draft summary + compliance
findings + risk rationale) and hands off to Human Approval, which is
deliberately NOT a graph node: it's a human action against the backend API
(see backend/src/application/handlers/workflow_handlers.py
RecordHumanApprovalHandler / PublishDocumentHandler)."""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from core.logging import get_logger
from prompts.loader import load_prompt
from state.workflow_state import WorkflowGraphState

logger = get_logger(__name__)


class ReviewerPreparationNode:
    def __init__(self, chat_model: BaseChatModel) -> None:
        self._chat_model = chat_model

    async def __call__(self, state: WorkflowGraphState) -> dict:
        user_prompt = (
            f"RISK LEVEL: {state.get('risk_level')}\n"
            f"RISK RATIONALE: {state.get('risk_rationale')}\n"
            f"COMPLIANCE FINDINGS: {state.get('compliance_findings')}\n\n"
            f"DRAFT:\n{state['draft_content']}"
        )
        response = await self._chat_model.ainvoke(
            [SystemMessage(content=load_prompt("reviewer_preparation")), HumanMessage(content=user_prompt)]
        )
        summary = response.content if isinstance(response.content, str) else str(response.content)
        logger.info("reviewer_preparation_completed", workflow_id=state.get("workflow_id"))
        return {"reviewer_summary": summary, "current_stage": "human_approval_pending"}

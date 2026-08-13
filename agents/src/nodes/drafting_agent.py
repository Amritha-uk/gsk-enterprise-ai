"""Drafting Agent — produces the regulatory document draft, grounded in
retrieved evidence (if any) and the Planner's plan."""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from core.logging import get_logger
from prompts.loader import load_prompt
from state.workflow_state import WorkflowGraphState

logger = get_logger(__name__)


class DraftingAgentNode:
    def __init__(self, chat_model: BaseChatModel) -> None:
        self._chat_model = chat_model

    async def __call__(self, state: WorkflowGraphState) -> dict:
        evidence_block = "\n\n".join(
            f"[{c['document_id']}] (score={c['score']:.2f}): {c['content'][:1000]}"
            for c in state.get("retrieved_chunks", [])
        ) or "No retrieved evidence — draft only from the source document below."

        retry_guidance = ""
        if state.get("verification_notes"):
            retry_guidance = (
                f"\n\nA PRIOR DRAFT FAILED VERIFICATION for this reason — fix it:\n"
                f"{state['verification_notes']}"
            )

        user_prompt = (
            f"PLAN:\n{state.get('plan', '')}\n\n"
            f"EVIDENCE:\n{evidence_block}\n\n"
            f"SOURCE DOCUMENT:\n{state['source_text'][:8000]}"
            f"{retry_guidance}"
        )
        response = await self._chat_model.ainvoke(
            [SystemMessage(content=load_prompt("drafting_agent")), HumanMessage(content=user_prompt)]
        )
        draft = response.content if isinstance(response.content, str) else str(response.content)
        attempts = state.get("draft_attempts", 0) + 1
        logger.info(
            "drafting_completed", workflow_id=state.get("workflow_id"), draft_length=len(draft), attempt=attempts
        )
        return {"draft_content": draft, "draft_attempts": attempts, "current_stage": "verification"}

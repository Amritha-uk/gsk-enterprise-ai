"""Planner — decomposes the source document into a retrieval + drafting plan
before any expensive retrieval or generation happens."""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from core.logging import get_logger
from prompts.loader import load_prompt
from state.workflow_state import WorkflowGraphState

logger = get_logger(__name__)


class PlannerNode:
    def __init__(self, chat_model: BaseChatModel) -> None:
        self._chat_model = chat_model

    async def __call__(self, state: WorkflowGraphState) -> dict:
        response = await self._chat_model.ainvoke(
            [
                SystemMessage(content=load_prompt("planner")),
                HumanMessage(content=state["source_text"][:8000]),
            ]
        )
        plan = response.content if isinstance(response.content, str) else str(response.content)
        logger.info("planner_completed", workflow_id=state.get("workflow_id"), plan_length=len(plan))
        return {"plan": plan, "current_stage": "routing"}

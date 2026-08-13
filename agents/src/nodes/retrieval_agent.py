"""Retrieval Agent — hybrid RAG search over Azure AI Search grounding the
Drafting agent in previously approved regulatory language and cited source
evidence (reduces hallucination risk, a hard GxP requirement)."""

from core.logging import get_logger
from state.workflow_state import WorkflowGraphState
from tools.retrieval_tools import RetrievalTool

logger = get_logger(__name__)


class RetrievalAgentNode:
    def __init__(self, retrieval_tool: RetrievalTool) -> None:
        self._tool = retrieval_tool

    async def __call__(self, state: WorkflowGraphState) -> dict:
        query = state.get("plan") or state["source_text"][:500]
        chunks = await self._tool.retrieve(query, top_k=8)
        logger.info(
            "retrieval_completed", workflow_id=state.get("workflow_id"), chunks_retrieved=len(chunks)
        )
        return {"retrieved_chunks": chunks, "current_stage": "drafting"}

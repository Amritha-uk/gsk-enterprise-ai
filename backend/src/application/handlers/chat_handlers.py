"""AI Chat handler — RAG-grounded Q&A over the same Azure AI Search index
the Retrieval Agent uses, so answers cite the same evidence base the
regulatory pipeline drafts from. This is a read-only convenience surface for
the Executive Dashboard / AI Chat screen — it never writes to a workflow."""

from application.dtos.chat_dto import ChatAnswerDto, ChatCitationDto
from application.interfaces.ai_search import AiSearchClient
from application.interfaces.llm_client import LlmClient
from application.queries.chat_query import AskChatQuestionQuery
from core.config import Settings
from core.logging import get_logger

logger = get_logger(__name__)

_SYSTEM_PROMPT = """You are the GSK Enterprise AI Platform assistant. Answer
the question ONLY using the provided evidence. Cite each claim inline as
[source: <document_id>]. If the evidence doesn't answer the question, say so
explicitly rather than guessing — this is a regulated pharmaceutical context
and unsupported answers are a compliance risk."""


class AskChatQuestionHandler:
    def __init__(self, ai_search: AiSearchClient, llm_client: LlmClient, settings: Settings) -> None:
        self._ai_search = ai_search
        self._llm = llm_client
        self._settings = settings

    async def handle(self, query: AskChatQuestionQuery) -> ChatAnswerDto:
        query_vector = await self._llm.embed(self._settings.model_deployment_embedding, query.question)
        results = await self._ai_search.hybrid_search(
            index_name="regulatory-documents",
            query_text=query.question,
            query_vector=query_vector,
            top_k=6,
        )
        evidence_block = "\n\n".join(
            f"[{r.document_id}] (score={r.score:.2f}): {r.content[:1000]}" for r in results
        ) or "No matching evidence found in the index."

        completion = await self._llm.complete(
            deployment=self._settings.model_deployment_fast,
            system_prompt=_SYSTEM_PROMPT,
            user_prompt=f"EVIDENCE:\n{evidence_block}\n\nQUESTION:\n{query.question}",
            temperature=0.1,
        )
        logger.info("chat_question_answered", asked_by=query.asked_by, citations=len(results))
        return ChatAnswerDto(
            answer=completion.content,
            citations=[
                ChatCitationDto(document_id=r.document_id, source_uri=r.source_uri, score=r.score)
                for r in results
            ],
        )

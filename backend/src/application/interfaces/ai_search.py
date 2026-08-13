from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SearchResult:
    document_id: str
    content: str
    score: float
    source_uri: str


class AiSearchClient(ABC):
    """Port over Azure AI Search — see infrastructure/azure/ai_search_client.py.
    Used by the Retrieval Agent for hybrid (vector + keyword + semantic) RAG."""

    @abstractmethod
    async def hybrid_search(
        self, index_name: str, query_text: str, query_vector: list[float], top_k: int = 10
    ) -> list[SearchResult]: ...

    @abstractmethod
    async def index_document(
        self, index_name: str, document_id: str, content: str, embedding: list[float], metadata: dict
    ) -> None: ...

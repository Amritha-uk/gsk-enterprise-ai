"""Azure AI Search client — hybrid (BM25 + vector + semantic re-ranking)
retrieval backing the Retrieval Agent. RBAC-only (disableLocalAuth on the
service), so auth is Managed Identity via azure-search-documents' aio client."""

from azure.search.documents.aio import SearchClient
from azure.search.documents.models import VectorizedQuery

from application.interfaces.ai_search import AiSearchClient as AiSearchClientPort
from application.interfaces.ai_search import SearchResult
from infrastructure.azure.credential import get_credential


class AzureAiSearchClient(AiSearchClientPort):
    def __init__(self, endpoint: str, client_id: str | None) -> None:
        self._endpoint = endpoint
        self._credential = get_credential(client_id)
        self._clients: dict[str, SearchClient] = {}

    def _client_for(self, index_name: str) -> SearchClient:
        if index_name not in self._clients:
            self._clients[index_name] = SearchClient(
                endpoint=self._endpoint, index_name=index_name, credential=self._credential
            )
        return self._clients[index_name]

    async def hybrid_search(
        self, index_name: str, query_text: str, query_vector: list[float], top_k: int = 10
    ) -> list[SearchResult]:
        client = self._client_for(index_name)
        vector_query = VectorizedQuery(vector=query_vector, k_nearest_neighbors=top_k, fields="content_vector")
        results = await client.search(
            search_text=query_text,
            vector_queries=[vector_query],
            query_type="semantic",
            semantic_configuration_name="default-semantic-config",
            top=top_k,
        )
        output: list[SearchResult] = []
        async for r in results:
            output.append(
                SearchResult(
                    document_id=r["document_id"],
                    content=r["content"],
                    score=r["@search.score"],
                    source_uri=r.get("source_uri", ""),
                )
            )
        return output

    async def index_document(
        self, index_name: str, document_id: str, content: str, embedding: list[float], metadata: dict
    ) -> None:
        client = self._client_for(index_name)
        await client.upload_documents(
            documents=[
                {
                    "document_id": document_id,
                    "content": content,
                    "content_vector": embedding,
                    **metadata,
                }
            ]
        )

    async def close(self) -> None:
        for client in self._clients.values():
            await client.close()

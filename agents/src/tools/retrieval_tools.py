"""Retrieval-Agent tools: hybrid (vector + keyword + semantic) search over
Azure AI Search, backing RAG grounding for the Drafting Agent."""

from azure.identity import get_bearer_token_provider
from azure.search.documents.aio import SearchClient
from azure.search.documents.models import VectorizedQuery
from langchain_openai import AzureOpenAIEmbeddings

from infrastructure.credential import get_credential, get_sync_credential

_COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"


class RetrievalTool:
    def __init__(
        self,
        search_endpoint: str,
        index_name: str,
        openai_endpoint: str,
        openai_api_version: str,
        embedding_deployment: str,
        client_id: str | None,
    ) -> None:
        self._search_client = SearchClient(
            endpoint=search_endpoint, index_name=index_name, credential=get_credential(client_id)
        )
        token_provider = get_bearer_token_provider(get_sync_credential(client_id), _COGNITIVE_SERVICES_SCOPE)
        self._embeddings = AzureOpenAIEmbeddings(
            azure_endpoint=openai_endpoint,
            api_version=openai_api_version,
            azure_deployment=embedding_deployment,
            azure_ad_token_provider=token_provider,
        )

    async def retrieve(self, query: str, top_k: int = 8) -> list[dict]:
        query_vector = await self._embeddings.aembed_query(query)
        vector_query = VectorizedQuery(vector=query_vector, k_nearest_neighbors=top_k, fields="content_vector")
        results = await self._search_client.search(
            search_text=query,
            vector_queries=[vector_query],
            query_type="semantic",
            semantic_configuration_name="default-semantic-config",
            top=top_k,
        )
        chunks: list[dict] = []
        async for r in results:
            chunks.append(
                {
                    "document_id": r["document_id"],
                    "content": r["content"],
                    "score": r["@search.score"],
                    "source_uri": r.get("source_uri", ""),
                }
            )
        return chunks

    async def close(self) -> None:
        await self._search_client.close()

"""Azure AI Document Intelligence — OCR/layout extraction feeding the
Retrieval Agent's chunking pipeline for scanned regulatory submissions."""

from azure.ai.documentintelligence.aio import DocumentIntelligenceClient as _SdkClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest

from infrastructure.azure.credential import get_credential


class DocumentIntelligenceClient:
    def __init__(self, endpoint: str, client_id: str | None) -> None:
        self._client = _SdkClient(endpoint=endpoint, credential=get_credential(client_id))

    async def analyze_layout(self, document_bytes: bytes) -> str:
        """Returns extracted plain text content from a prebuilt-layout analysis."""
        poller = await self._client.begin_analyze_document(
            "prebuilt-layout",
            AnalyzeDocumentRequest(bytes_source=document_bytes),
        )
        result = await poller.result()
        return result.content or ""

    async def close(self) -> None:
        await self._client.close()

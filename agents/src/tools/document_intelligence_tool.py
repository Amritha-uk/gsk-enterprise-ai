from azure.ai.documentintelligence.aio import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest

from infrastructure.credential import get_credential


class DocumentIntelligenceTool:
    def __init__(self, endpoint: str, client_id: str | None) -> None:
        self._client = DocumentIntelligenceClient(endpoint=endpoint, credential=get_credential(client_id))

    async def extract_text(self, document_bytes: bytes) -> str:
        poller = await self._client.begin_analyze_document(
            "prebuilt-layout", AnalyzeDocumentRequest(bytes_source=document_bytes)
        )
        result = await poller.result()
        return result.content or ""

    async def close(self) -> None:
        await self._client.close()

from dataclasses import asdict

from azure.core.exceptions import ResourceNotFoundError

from domain.entities.document import Document, SourceChannel
from domain.repositories.document_repository import DocumentRepository
from domain.value_objects.risk_level import DocumentStatus
from infrastructure.persistence.cosmos_client_factory import CosmosClientFactory

_CONTAINER = "document-metadata"


def _to_item(document: Document) -> dict:
    item = asdict(document)
    item["id"] = document.document_id
    item["uploaded_at"] = document.uploaded_at.isoformat()
    item["status"] = document.status.value
    item["source_channel"] = document.source_channel.value
    return item


def _from_item(item: dict) -> Document:
    document = Document(
        document_id=item["document_id"],
        title=item["title"],
        source_blob_uri=item["source_blob_uri"],
        content_type=item["content_type"],
        status=DocumentStatus(item["status"]),
        uploaded_by=item["uploaded_by"],
        metadata=item.get("metadata", {}),
        workflow_id=item.get("workflow_id"),
        checksum_sha256=item.get("checksum_sha256", ""),
        # Default to manual_upload for documents written before this field
        # existed — backward compatible with the earlier schema.
        source_channel=SourceChannel(item.get("source_channel", SourceChannel.MANUAL_UPLOAD.value)),
        source_reference=item.get("source_reference", ""),
    )
    return document


class CosmosDocumentRepository(DocumentRepository):
    def __init__(self, factory: CosmosClientFactory) -> None:
        self._container = factory.container(_CONTAINER)

    async def get(self, document_id: str) -> Document | None:
        try:
            item = await self._container.read_item(item=document_id, partition_key=document_id)
        except ResourceNotFoundError:
            return None
        return _from_item(item)

    async def save(self, document: Document) -> None:
        await self._container.upsert_item(_to_item(document))

    async def list_by_status(self, status: str, limit: int = 50) -> list[Document]:
        query = "SELECT TOP @limit * FROM c WHERE c.status = @status ORDER BY c.uploaded_at DESC"
        params = [{"name": "@limit", "value": limit}, {"name": "@status", "value": status}]
        items = self._container.query_items(query=query, parameters=params)
        return [_from_item(item) async for item in items]

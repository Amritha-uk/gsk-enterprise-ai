"""Shared ingestion pipeline entry point for every intake channel (email,
SharePoint, and — via the same schema — the backend's manual upload path).
Writes to the exact same `document-metadata` / `audit-events` Cosmos
containers and `q-document-ingested` Service Bus queue the backend's
UploadDocumentHandler uses (see
backend/src/application/handlers/document_handlers.py) — the wire contract,
not shared code, is what keeps these independently-deployed services
interoperable. Changing the document-metadata JSON shape here without
updating backend/src/infrastructure/persistence/cosmos_document_repository.py
(and vice versa) is a breaking change."""

import hashlib
from datetime import datetime, timezone
from uuid import uuid4

from ingestion.file_type_router import (
    ExtractionMethod,
    RoutedFile,
    classify_file,
    expand_if_archive,
    parse_eml,
)
from infrastructure.blob_client import BlobClient
from infrastructure.cosmos_client import CosmosClientFactory
from infrastructure.document_intelligence_client import DocumentIntelligenceClient
from infrastructure.service_bus_client import ServiceBusPublisher

_SOURCE_DOCUMENTS_CONTAINER = "source-documents"
_QUARANTINE_CONTAINER = "quarantine"


class IngestionPipeline:
    def __init__(
        self,
        blob_client: BlobClient,
        cosmos_factory: CosmosClientFactory,
        doc_intelligence: DocumentIntelligenceClient,
        service_bus: ServiceBusPublisher,
    ) -> None:
        self._blobs = blob_client
        self._documents = cosmos_factory.container("document-metadata")
        self._audit = cosmos_factory.container("audit-events")
        self._doc_intelligence = doc_intelligence
        self._service_bus = service_bus

    async def ingest(
        self,
        filename: str,
        content_type: str,
        data: bytes,
        source_channel: str,
        source_reference: str,
        actor_id: str,
        correlation_id: str | None = None,
    ) -> list[str]:
        """Ingests one inbound item, expanding zip archives and email
        attachments as needed. Returns the list of document_ids created —
        one email with N attachments produces N+1 documents (the body plus
        each attachment), each independently workflow-able."""
        correlation_id = correlation_id or str(uuid4())
        routed_files = expand_if_archive(filename, data)

        document_ids: list[str] = []
        for routed in routed_files:
            if routed.extraction_method == ExtractionMethod.EMAIL_MESSAGE:
                document_ids.extend(
                    await self._ingest_email(routed, source_channel, source_reference, actor_id, correlation_id)
                )
            else:
                document_id = await self._ingest_single_file(
                    routed, source_channel, source_reference, actor_id, correlation_id
                )
                document_ids.append(document_id)
        return document_ids

    async def _ingest_email(
        self, routed: RoutedFile, source_channel: str, source_reference: str, actor_id: str, correlation_id: str
    ) -> list[str]:
        parsed = parse_eml(routed.data)
        document_ids = []

        if parsed.body_text.strip():
            body_file = RoutedFile(
                filename=f"{parsed.subject or 'email'}.txt",
                content_type="text/plain",
                data=parsed.body_text.encode("utf-8"),
                extraction_method=ExtractionMethod.PLAIN_TEXT,
            )
            document_ids.append(
                await self._ingest_single_file(body_file, source_channel, source_reference, actor_id, correlation_id)
            )

        for attachment_name, attachment_bytes in parsed.attachments:
            classified = classify_file(attachment_name, "application/octet-stream", attachment_bytes)
            document_ids.append(
                await self._ingest_single_file(classified, source_channel, source_reference, actor_id, correlation_id)
            )

        return document_ids

    async def _ingest_single_file(
        self, routed: RoutedFile, source_channel: str, source_reference: str, actor_id: str, correlation_id: str
    ) -> str:
        document_id = str(uuid4())
        checksum = hashlib.sha256(routed.data).hexdigest()

        try:
            source_blob_uri = await self._blobs.upload(
                container=_SOURCE_DOCUMENTS_CONTAINER,
                blob_name=f"{document_id}/{routed.filename}",
                data=routed.data,
                content_type=routed.content_type,
            )
            status = "uploaded"
            quarantine_reason = None
        except Exception as exc:  # noqa: BLE001 — any upload failure quarantines rather than crashes the poller
            source_blob_uri = await self._blobs.upload(
                container=_QUARANTINE_CONTAINER,
                blob_name=f"{document_id}/{routed.filename}",
                data=routed.data,
                content_type=routed.content_type,
            )
            status = "quarantined"
            quarantine_reason = str(exc)

        now = datetime.now(timezone.utc).isoformat()
        document_item = {
            "id": document_id,
            "document_id": document_id,
            "title": routed.filename,
            "source_blob_uri": source_blob_uri,
            "content_type": routed.content_type,
            "status": status,
            "uploaded_by": f"system:{source_channel}-ingestion",
            "uploaded_at": now,
            "metadata": {"quarantine_reason": quarantine_reason} if quarantine_reason else {},
            "workflow_id": None,
            "checksum_sha256": checksum,
            "source_channel": source_channel,
            "source_reference": source_reference,
        }
        await self._documents.upsert_item(document_item)

        await self._audit.create_item(
            {
                "id": str(uuid4()),
                "entity_id": document_id,
                "action": "document_uploaded",
                "actor_id": f"system:{source_channel}-ingestion",
                "actor_type": "system",
                "occurred_at": now,
                "before_state": None,
                "after_state": {"status": status, "source_channel": source_channel, "checksum": checksum},
                "correlation_id": correlation_id,
                "ip_address": None,
            }
        )

        if status == "uploaded":
            await self._service_bus.publish_to_queue(
                "q-document-ingested",
                {
                    "event_type": "DocumentIngestedEvent",
                    "document_id": document_id,
                    "source_blob_uri": source_blob_uri,
                    "correlation_id": correlation_id,
                    "occurred_at": now,
                },
                correlation_id=correlation_id,
            )

        return document_id

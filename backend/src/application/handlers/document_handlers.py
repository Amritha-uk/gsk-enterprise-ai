"""Command/query handlers for the Document aggregate."""

import hashlib

from application.commands.upload_document import UploadDocumentCommand
from application.dtos.document_dto import DocumentDto
from application.interfaces.blob_storage import BlobStorageClient
from application.interfaces.message_publisher import MessagePublisher
from application.queries.get_document import GetDocumentQuery
from core.exceptions import EntityNotFoundError
from core.logging import get_logger
from domain.entities.audit_event import AuditAction, AuditEvent
from domain.entities.document import Document
from domain.events.domain_events import DocumentIngestedEvent
from domain.repositories.audit_repository import AuditRepository
from domain.repositories.document_repository import DocumentRepository

logger = get_logger(__name__)


def _to_dto(document: Document) -> DocumentDto:
    return DocumentDto(
        document_id=document.document_id,
        title=document.title,
        status=document.status.value,
        source_blob_uri=document.source_blob_uri,
        workflow_id=document.workflow_id,
        uploaded_by=document.uploaded_by,
        uploaded_at=document.uploaded_at.isoformat(),
    )


class UploadDocumentHandler:
    def __init__(
        self,
        document_repository: DocumentRepository,
        blob_storage: BlobStorageClient,
        message_publisher: MessagePublisher,
        audit_repository: AuditRepository,
    ) -> None:
        self._documents = document_repository
        self._blobs = blob_storage
        self._publisher = message_publisher
        self._audit = audit_repository

    async def handle(self, command: UploadDocumentCommand) -> DocumentDto:
        checksum = hashlib.sha256(command.file_bytes).hexdigest()
        document = Document(
            title=command.title,
            content_type=command.content_type,
            uploaded_by=command.uploaded_by,
            checksum_sha256=checksum,
        )
        blob_name = f"{document.document_id}/{document.title}"
        document.source_blob_uri = await self._blobs.upload(
            container="source-documents",
            blob_name=blob_name,
            data=command.file_bytes,
            content_type=command.content_type,
        )
        await self._documents.save(document)

        await self._publisher.publish_to_queue(
            "q-document-ingested",
            DocumentIngestedEvent(
                document_id=document.document_id,
                source_blob_uri=document.source_blob_uri,
                correlation_id=command.correlation_id,
            ),
        )
        await self._audit.append(
            AuditEvent(
                entity_id=document.document_id,
                action=AuditAction.DOCUMENT_UPLOADED,
                actor_id=command.uploaded_by,
                actor_type="user",
                after_state={"status": document.status.value, "checksum": checksum},
                correlation_id=command.correlation_id,
            )
        )
        logger.info("document_uploaded", document_id=document.document_id)
        return _to_dto(document)


class GetDocumentHandler:
    def __init__(self, document_repository: DocumentRepository) -> None:
        self._documents = document_repository

    async def handle(self, query: GetDocumentQuery) -> DocumentDto:
        document = await self._documents.get(query.document_id)
        if document is None:
            raise EntityNotFoundError("Document", query.document_id)
        return _to_dto(document)

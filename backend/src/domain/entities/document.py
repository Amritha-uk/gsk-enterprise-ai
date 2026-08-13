"""Document — a source regulatory/clinical artifact uploaded for processing.
Framework-free: no Pydantic/FastAPI imports here (Clean Architecture domain
layer). DTOs in application/dtos map to/from this entity at the boundary.

Documents can enter the platform through more than one channel — see
`source_channel` — but every channel converges on this same entity and the
same `document-metadata` Cosmos container, so downstream code (workflow
start, audit trail, Retrieval Agent) never needs to know how a document
arrived. See docs/architecture/ingestion.md."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from uuid import uuid4

from domain.value_objects.risk_level import DocumentStatus


class SourceChannel(StrEnum):
    MANUAL_UPLOAD = "manual_upload"
    EMAIL = "email"
    SHAREPOINT = "sharepoint"


@dataclass
class Document:
    document_id: str = field(default_factory=lambda: str(uuid4()))
    title: str = ""
    source_blob_uri: str = ""
    content_type: str = "application/pdf"
    status: DocumentStatus = DocumentStatus.UPLOADED
    uploaded_by: str = ""
    uploaded_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict = field(default_factory=dict)
    workflow_id: str | None = None
    checksum_sha256: str = ""
    source_channel: SourceChannel = SourceChannel.MANUAL_UPLOAD
    # Traceability back to the origin item: email message ID for `email`,
    # SharePoint drive item ID for `sharepoint`, empty for manual uploads.
    source_reference: str = ""

    def mark_processing(self) -> None:
        if self.status != DocumentStatus.UPLOADED:
            raise ValueError(f"Cannot start processing from status {self.status}")
        self.status = DocumentStatus.PROCESSING

    def attach_to_workflow(self, workflow_id: str) -> None:
        self.workflow_id = workflow_id
        self.status = DocumentStatus.IN_WORKFLOW

    def quarantine(self, reason: str) -> None:
        self.status = DocumentStatus.QUARANTINED
        self.metadata["quarantine_reason"] = reason

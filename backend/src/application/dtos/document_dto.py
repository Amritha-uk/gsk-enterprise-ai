from dataclasses import dataclass


@dataclass(frozen=True)
class DocumentDto:
    document_id: str
    title: str
    status: str
    source_blob_uri: str
    workflow_id: str | None
    uploaded_by: str
    uploaded_at: str

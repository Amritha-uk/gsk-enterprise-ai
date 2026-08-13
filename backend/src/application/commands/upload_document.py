from dataclasses import dataclass


@dataclass(frozen=True)
class UploadDocumentCommand:
    title: str
    content_type: str
    uploaded_by: str
    file_bytes: bytes
    correlation_id: str | None = None

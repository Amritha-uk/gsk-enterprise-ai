from dataclasses import dataclass


@dataclass(frozen=True)
class GetDocumentQuery:
    document_id: str

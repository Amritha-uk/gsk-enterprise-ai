from dataclasses import dataclass


@dataclass(frozen=True)
class StartWorkflowCommand:
    document_id: str
    triggered_by: str
    correlation_id: str | None = None

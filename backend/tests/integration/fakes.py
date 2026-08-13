"""In-memory fakes implementing the application-layer ports, used by
integration tests to exercise real handler logic without touching Azure.
These are test doubles, not mocks of behavior — they implement the full
contract (domain/repositories/*.py, application/interfaces/*.py) faithfully."""

from domain.entities.audit_event import AuditEvent
from domain.entities.document import Document
from domain.entities.workflow_execution import WorkflowExecution
from domain.repositories.audit_repository import AuditRepository
from domain.repositories.document_repository import DocumentRepository
from domain.repositories.workflow_repository import WorkflowRepository


class InMemoryDocumentRepository(DocumentRepository):
    def __init__(self) -> None:
        self._store: dict[str, Document] = {}

    async def get(self, document_id: str) -> Document | None:
        return self._store.get(document_id)

    async def save(self, document: Document) -> None:
        self._store[document.document_id] = document

    async def list_by_status(self, status: str, limit: int = 50) -> list[Document]:
        return [d for d in self._store.values() if d.status.value == status][:limit]


class InMemoryWorkflowRepository(WorkflowRepository):
    def __init__(self) -> None:
        self._workflows: dict[str, WorkflowExecution] = {}
        self._steps: list = []

    async def get(self, workflow_id: str) -> WorkflowExecution | None:
        return self._workflows.get(workflow_id)

    async def save(self, workflow: WorkflowExecution) -> None:
        self._workflows[workflow.workflow_id] = workflow

    async def list_pending_human_approval(self, limit: int = 50) -> list[WorkflowExecution]:
        return [
            w for w in self._workflows.values() if w.current_stage.value == "human_approval_pending"
        ][:limit]

    async def append_agent_step(self, step) -> None:
        self._steps.append(step)

    async def list_agent_steps(self, workflow_id: str) -> list:
        return [s for s in self._steps if s.workflow_id == workflow_id]


class InMemoryAuditRepository(AuditRepository):
    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    async def append(self, event: AuditEvent) -> None:
        self._events.append(event)

    async def list_for_entity(self, entity_id: str, limit: int = 100) -> list[AuditEvent]:
        return [e for e in self._events if e.entity_id == entity_id][:limit]


class InMemoryBlobStorage:
    def __init__(self) -> None:
        self._blobs: dict[str, bytes] = {}

    async def upload(self, container: str, blob_name: str, data: bytes, content_type: str) -> str:
        key = f"{container}/{blob_name}"
        self._blobs[key] = data
        return f"https://fake.blob.core.windows.net/{key}"

    async def download_stream(self, container: str, blob_name: str):
        yield self._blobs[f"{container}/{blob_name}"]

    async def generate_read_sas_url(self, container: str, blob_name: str, expiry_minutes: int = 15) -> str:
        return f"https://fake.blob.core.windows.net/{container}/{blob_name}?sas=fake"


class InMemoryMessagePublisher:
    def __init__(self) -> None:
        self.published: list[tuple[str, object]] = []

    async def publish_to_queue(self, queue_name: str, event) -> None:
        self.published.append((queue_name, event))


class InMemoryEventPublisher:
    def __init__(self) -> None:
        self.published: list[tuple[str, str, object]] = []

    async def publish_event(self, event_type: str, subject: str, event) -> None:
        self.published.append((event_type, subject, event))

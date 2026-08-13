"""Integration test: upload -> start workflow -> approve -> publish, exercising
real handler + domain logic end-to-end against in-memory fakes (see fakes.py)
instead of live Azure services."""

import pytest

from application.commands.record_human_approval import PublishDocumentCommand, RecordHumanApprovalCommand
from application.commands.start_workflow import StartWorkflowCommand
from application.commands.upload_document import UploadDocumentCommand
from application.handlers.document_handlers import UploadDocumentHandler
from application.handlers.workflow_handlers import (
    PublishDocumentHandler,
    RecordHumanApprovalHandler,
    StartWorkflowHandler,
)
from core.exceptions import ComplianceGateError
from domain.entities.audit_event import AuditAction

from .fakes import (
    InMemoryAuditRepository,
    InMemoryBlobStorage,
    InMemoryDocumentRepository,
    InMemoryEventPublisher,
    InMemoryMessagePublisher,
    InMemoryWorkflowRepository,
)


@pytest.mark.asyncio
async def test_full_document_lifecycle_reaches_published_only_after_approval():
    documents = InMemoryDocumentRepository()
    workflows = InMemoryWorkflowRepository()
    audit = InMemoryAuditRepository()
    blobs = InMemoryBlobStorage()
    messages = InMemoryMessagePublisher()
    events = InMemoryEventPublisher()

    upload_handler = UploadDocumentHandler(documents, blobs, messages, audit)
    start_handler = StartWorkflowHandler(workflows, documents, messages, audit)
    approve_handler = RecordHumanApprovalHandler(workflows, events, audit)
    publish_handler = PublishDocumentHandler(workflows, documents, events, messages, audit)

    document = await upload_handler.handle(
        UploadDocumentCommand(
            title="stability-report.pdf",
            content_type="application/pdf",
            uploaded_by="user-123",
            file_bytes=b"fake pdf bytes",
        )
    )
    assert document.status == "uploaded"
    assert messages.published[0][0] == "q-document-ingested"

    workflow = await start_handler.handle(
        StartWorkflowCommand(document_id=document.document_id, triggered_by="user-123")
    )
    assert workflow.current_stage == "submitted"

    # Simulate the agents worker driving the workflow to human_approval_pending
    # (in production this happens via agents/src/worker.py against Cosmos;
    # here we manipulate the in-memory repository directly for the test).
    stored_workflow = await workflows.get(workflow.workflow_id)
    while stored_workflow.current_stage.value != "human_approval_pending":
        stored_workflow.advance_to(_next_stage(stored_workflow.current_stage))
    await workflows.save(stored_workflow)

    # Publish blocked before any approval — the compliance gate.
    with pytest.raises(ComplianceGateError):
        await publish_handler.handle(
            PublishDocumentCommand(workflow_id=workflow.workflow_id, actor_id="approver-1")
        )

    await approve_handler.handle(
        RecordHumanApprovalCommand(workflow_id=workflow.workflow_id, reviewer_user_id="reviewer-1")
    )

    published = await publish_handler.handle(
        PublishDocumentCommand(workflow_id=workflow.workflow_id, actor_id="approver-1")
    )
    assert published.current_stage == "published"

    published_document = await documents.get(document.document_id)
    assert published_document.status.value == "published"

    audit_trail = await audit.list_for_entity(workflow.workflow_id)
    actions = {e.action for e in audit_trail}
    assert AuditAction.WORKFLOW_STARTED in actions
    assert AuditAction.HUMAN_APPROVAL_GRANTED in actions
    assert AuditAction.DOCUMENT_PUBLISHED in actions

    # Both the Event Grid notification and the durable Service Bus handoff fired.
    assert any(e[0] == "GSK.EAIP.DocumentPublished" for e in events.published)
    assert any(q == "q-publish-approved" for q, _ in messages.published)


def _next_stage(current):
    from domain.value_objects.workflow_stage import PIPELINE_ORDER

    idx = PIPELINE_ORDER.index(current)
    return PIPELINE_ORDER[idx + 1]

"""Command/query handlers for the WorkflowExecution aggregate — the core
regulatory pipeline state machine. PublishDocumentHandler enforces the
platform's central compliance invariant: no publish without human approval."""

from application.commands.record_human_approval import (
    PublishDocumentCommand,
    RecordHumanApprovalCommand,
    RejectWorkflowCommand,
)
from application.commands.start_workflow import StartWorkflowCommand
from application.dtos.workflow_dto import AgentStepDto, WorkflowStatusDto
from application.interfaces.message_publisher import EventPublisher, MessagePublisher
from application.queries.get_workflow_status import (
    GetWorkflowStatusQuery,
    ListPendingReviewsQuery,
)
from core.exceptions import EntityNotFoundError
from core.logging import get_logger
from domain.entities.audit_event import AuditAction, AuditEvent
from domain.entities.workflow_execution import WorkflowExecution
from domain.events.domain_events import (
    DocumentPublishedEvent,
    HumanApprovalGrantedEvent,
    WorkflowRejectedEvent,
    WorkflowTriggeredEvent,
)
from domain.repositories.audit_repository import AuditRepository
from domain.repositories.document_repository import DocumentRepository
from domain.repositories.workflow_repository import WorkflowRepository
from domain.value_objects.risk_level import DocumentStatus

logger = get_logger(__name__)


def _to_status_dto(workflow: WorkflowExecution, steps: list) -> WorkflowStatusDto:
    return WorkflowStatusDto(
        workflow_id=workflow.workflow_id,
        document_id=workflow.document_id,
        current_stage=workflow.current_stage.value,
        risk_level=workflow.risk_level.value if workflow.risk_level else None,
        started_at=workflow.started_at.isoformat(),
        updated_at=workflow.updated_at.isoformat(),
        completed_at=workflow.completed_at.isoformat() if workflow.completed_at else None,
        human_approvals_count=len(workflow.human_approvals),
        required_approval_count=workflow.required_approval_count(),
        steps=[
            AgentStepDto(
                step_id=s.step_id,
                stage=s.stage.value,
                agent_name=s.agent_name,
                started_at=s.started_at.isoformat(),
                completed_at=s.completed_at.isoformat() if s.completed_at else None,
                succeeded=s.succeeded,
                output_summary=s.output_summary,
                duration_ms=s.duration_ms,
            )
            for s in steps
        ],
    )


class StartWorkflowHandler:
    def __init__(
        self,
        workflow_repository: WorkflowRepository,
        document_repository: DocumentRepository,
        message_publisher: MessagePublisher,
        audit_repository: AuditRepository,
    ) -> None:
        self._workflows = workflow_repository
        self._documents = document_repository
        self._publisher = message_publisher
        self._audit = audit_repository

    async def handle(self, command: StartWorkflowCommand) -> WorkflowStatusDto:
        document = await self._documents.get(command.document_id)
        if document is None:
            raise EntityNotFoundError("Document", command.document_id)

        workflow = WorkflowExecution(document_id=document.document_id)
        document.attach_to_workflow(workflow.workflow_id)

        await self._workflows.save(workflow)
        await self._documents.save(document)

        await self._publisher.publish_to_queue(
            "q-agent-workflow-triggered",
            WorkflowTriggeredEvent(
                workflow_id=workflow.workflow_id,
                document_id=document.document_id,
                correlation_id=command.correlation_id,
            ),
        )
        await self._audit.append(
            AuditEvent(
                entity_id=workflow.workflow_id,
                action=AuditAction.WORKFLOW_STARTED,
                actor_id=command.triggered_by,
                after_state={"document_id": document.document_id},
                correlation_id=command.correlation_id,
            )
        )
        logger.info("workflow_started", workflow_id=workflow.workflow_id, document_id=document.document_id)
        return _to_status_dto(workflow, [])


class RecordHumanApprovalHandler:
    def __init__(
        self,
        workflow_repository: WorkflowRepository,
        event_publisher: EventPublisher,
        audit_repository: AuditRepository,
    ) -> None:
        self._workflows = workflow_repository
        self._events = event_publisher
        self._audit = audit_repository

    async def handle(self, command: RecordHumanApprovalCommand) -> WorkflowStatusDto:
        workflow = await self._workflows.get(command.workflow_id)
        if workflow is None:
            raise EntityNotFoundError("WorkflowExecution", command.workflow_id)

        workflow.record_human_approval(command.reviewer_user_id)
        await self._workflows.save(workflow)

        await self._events.publish_event(
            "GSK.EAIP.HumanApprovalGranted",
            f"workflows/{workflow.workflow_id}",
            HumanApprovalGrantedEvent(
                workflow_id=workflow.workflow_id,
                reviewer_user_id=command.reviewer_user_id,
                correlation_id=command.correlation_id,
            ),
        )
        await self._audit.append(
            AuditEvent(
                entity_id=workflow.workflow_id,
                action=AuditAction.HUMAN_APPROVAL_GRANTED,
                actor_id=command.reviewer_user_id,
                after_state={"comments": command.comments},
                correlation_id=command.correlation_id,
            )
        )
        steps = await self._workflows.list_agent_steps(workflow.workflow_id)
        return _to_status_dto(workflow, steps)


class RejectWorkflowHandler:
    def __init__(
        self,
        workflow_repository: WorkflowRepository,
        event_publisher: EventPublisher,
        audit_repository: AuditRepository,
    ) -> None:
        self._workflows = workflow_repository
        self._events = event_publisher
        self._audit = audit_repository

    async def handle(self, command: RejectWorkflowCommand) -> WorkflowStatusDto:
        workflow = await self._workflows.get(command.workflow_id)
        if workflow is None:
            raise EntityNotFoundError("WorkflowExecution", command.workflow_id)

        workflow.reject(command.reason)
        await self._workflows.save(workflow)

        await self._events.publish_event(
            "GSK.EAIP.WorkflowRejected",
            f"workflows/{workflow.workflow_id}",
            WorkflowRejectedEvent(
                workflow_id=workflow.workflow_id, reason=command.reason, correlation_id=command.correlation_id
            ),
        )
        await self._audit.append(
            AuditEvent(
                entity_id=workflow.workflow_id,
                action=AuditAction.WORKFLOW_REJECTED,
                actor_id=command.reviewer_user_id,
                after_state={"reason": command.reason},
                correlation_id=command.correlation_id,
            )
        )
        steps = await self._workflows.list_agent_steps(workflow.workflow_id)
        return _to_status_dto(workflow, steps)


class PublishDocumentHandler:
    """Enforces the platform's core GxP invariant: WorkflowExecution.publish()
    raises ComplianceGateError (mapped to HTTP 409 by the API layer) if the
    required number of human approvals has not been recorded."""

    def __init__(
        self,
        workflow_repository: WorkflowRepository,
        document_repository: DocumentRepository,
        event_publisher: EventPublisher,
        message_publisher: MessagePublisher,
        audit_repository: AuditRepository,
    ) -> None:
        self._workflows = workflow_repository
        self._documents = document_repository
        self._events = event_publisher
        self._messages = message_publisher
        self._audit = audit_repository

    async def handle(self, command: PublishDocumentCommand) -> WorkflowStatusDto:
        workflow = await self._workflows.get(command.workflow_id)
        if workflow is None:
            raise EntityNotFoundError("WorkflowExecution", command.workflow_id)

        workflow.publish()  # raises ComplianceGateError if gate unsatisfied
        await self._workflows.save(workflow)

        document = await self._documents.get(workflow.document_id)
        if document is not None:
            document.status = DocumentStatus.PUBLISHED
            await self._documents.save(document)

        published_event = DocumentPublishedEvent(
            workflow_id=workflow.workflow_id,
            document_id=workflow.document_id,
            correlation_id=command.correlation_id,
        )
        # Event Grid: lightweight fan-out notification (Logic Apps, webhooks).
        await self._events.publish_event(
            "GSK.EAIP.DocumentPublished", f"workflows/{workflow.workflow_id}", published_event
        )
        # Service Bus queue: guaranteed-delivery handoff for downstream
        # systems that must not miss a publish event (e.g. a future
        # regulatory submission gateway) — distinct from Event Grid's
        # best-effort webhook delivery.
        await self._messages.publish_to_queue("q-publish-approved", published_event)
        await self._audit.append(
            AuditEvent(
                entity_id=workflow.workflow_id,
                action=AuditAction.DOCUMENT_PUBLISHED,
                actor_id=command.actor_id,
                after_state={"stage": workflow.current_stage.value},
                correlation_id=command.correlation_id,
            )
        )
        logger.info("document_published", workflow_id=workflow.workflow_id)
        steps = await self._workflows.list_agent_steps(workflow.workflow_id)
        return _to_status_dto(workflow, steps)


class GetWorkflowStatusHandler:
    def __init__(self, workflow_repository: WorkflowRepository) -> None:
        self._workflows = workflow_repository

    async def handle(self, query: GetWorkflowStatusQuery) -> WorkflowStatusDto:
        workflow = await self._workflows.get(query.workflow_id)
        if workflow is None:
            raise EntityNotFoundError("WorkflowExecution", query.workflow_id)
        steps = await self._workflows.list_agent_steps(query.workflow_id)
        return _to_status_dto(workflow, steps)


class ListPendingReviewsHandler:
    def __init__(self, workflow_repository: WorkflowRepository) -> None:
        self._workflows = workflow_repository

    async def handle(self, query: ListPendingReviewsQuery) -> list[WorkflowStatusDto]:
        workflows = await self._workflows.list_pending_human_approval(query.limit)
        return [_to_status_dto(w, []) for w in workflows]

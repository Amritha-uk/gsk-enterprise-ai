from fastapi import APIRouter, Depends

from application.commands.record_human_approval import (
    PublishDocumentCommand,
    RecordHumanApprovalCommand,
    RejectWorkflowCommand,
)
from application.commands.start_workflow import StartWorkflowCommand
from application.dtos.workflow_dto import WorkflowStatusDto
from application.mediator import Mediator
from application.queries.get_workflow_status import GetWorkflowStatusQuery, ListPendingReviewsQuery
from api.dependencies.auth import get_current_principal, require_role
from api.dependencies.mediator import get_mediator
from api.v1.schemas.workflow_schemas import RejectWorkflowRequest
from infrastructure.auth.entra_id_jwt_validator import AuthenticatedPrincipal

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.post("/{document_id}/start", response_model=WorkflowStatusDto, status_code=201)
async def start_workflow(
    document_id: str,
    mediator: Mediator = Depends(get_mediator),
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> WorkflowStatusDto:
    command = StartWorkflowCommand(document_id=document_id, triggered_by=principal.object_id)
    return await mediator.send(command)


@router.get("/pending-review", response_model=list[WorkflowStatusDto])
async def list_pending_reviews(
    limit: int = 50,
    mediator: Mediator = Depends(get_mediator),
    _principal: AuthenticatedPrincipal = Depends(require_role("Reviewer")),
) -> list[WorkflowStatusDto]:
    return await mediator.send(ListPendingReviewsQuery(limit=limit))


@router.get("/{workflow_id}", response_model=WorkflowStatusDto)
async def get_workflow_status(
    workflow_id: str,
    mediator: Mediator = Depends(get_mediator),
    _principal: AuthenticatedPrincipal = Depends(get_current_principal),
) -> WorkflowStatusDto:
    return await mediator.send(GetWorkflowStatusQuery(workflow_id=workflow_id))


@router.post("/{workflow_id}/approve", response_model=WorkflowStatusDto)
async def approve_workflow(
    workflow_id: str,
    mediator: Mediator = Depends(get_mediator),
    principal: AuthenticatedPrincipal = Depends(require_role("Reviewer")),
) -> WorkflowStatusDto:
    command = RecordHumanApprovalCommand(workflow_id=workflow_id, reviewer_user_id=principal.object_id)
    return await mediator.send(command)


@router.post("/{workflow_id}/reject", response_model=WorkflowStatusDto)
async def reject_workflow(
    workflow_id: str,
    body: RejectWorkflowRequest,
    mediator: Mediator = Depends(get_mediator),
    principal: AuthenticatedPrincipal = Depends(require_role("Reviewer")),
) -> WorkflowStatusDto:
    command = RejectWorkflowCommand(
        workflow_id=workflow_id, reviewer_user_id=principal.object_id, reason=body.reason
    )
    return await mediator.send(command)


@router.post("/{workflow_id}/publish", response_model=WorkflowStatusDto)
async def publish_document(
    workflow_id: str,
    mediator: Mediator = Depends(get_mediator),
    principal: AuthenticatedPrincipal = Depends(require_role("Approver")),
) -> WorkflowStatusDto:
    # PublishDocumentHandler raises ComplianceGateError -> HTTP 409 if the
    # required human-approval count has not been met (see error_handler.py).
    command = PublishDocumentCommand(workflow_id=workflow_id, actor_id=principal.object_id)
    return await mediator.send(command)

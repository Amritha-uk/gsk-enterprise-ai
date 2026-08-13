from fastapi import APIRouter, Depends

from application.mediator import Mediator
from application.queries.get_workflow_status import GetAuditTrailQuery
from api.dependencies.auth import get_current_principal, require_role
from api.dependencies.mediator import get_mediator
from infrastructure.auth.entra_id_jwt_validator import AuthenticatedPrincipal

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/{entity_id}")
async def get_audit_trail(
    entity_id: str,
    limit: int = 100,
    mediator: Mediator = Depends(get_mediator),
    _principal: AuthenticatedPrincipal = Depends(require_role("Auditor")),
) -> list[dict]:
    return await mediator.send(GetAuditTrailQuery(entity_id=entity_id, limit=limit))

from fastapi import APIRouter, Depends

from application.dtos.evaluation_dto import EvaluationSummaryDto
from application.mediator import Mediator
from application.queries.get_evaluation_summary import GetEvaluationSummaryQuery
from api.dependencies.auth import get_current_principal, require_role
from api.dependencies.mediator import get_mediator
from infrastructure.auth.entra_id_jwt_validator import AuthenticatedPrincipal

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.get("/summary", response_model=EvaluationSummaryDto)
async def get_evaluation_summary(
    suite_name: str | None = None,
    limit: int = 20,
    mediator: Mediator = Depends(get_mediator),
    _principal: AuthenticatedPrincipal = Depends(require_role("Admin")),
) -> EvaluationSummaryDto:
    return await mediator.send(GetEvaluationSummaryQuery(suite_name=suite_name, limit=limit))

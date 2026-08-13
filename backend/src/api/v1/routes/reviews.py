from fastapi import APIRouter, Depends

from application.dtos.review_assignment_dto import ReviewAssignmentDto
from application.mediator import Mediator
from application.queries.list_my_review_assignments import ListMyReviewAssignmentsQuery
from api.dependencies.auth import get_current_principal, require_role
from api.dependencies.mediator import get_mediator
from infrastructure.auth.entra_id_jwt_validator import AuthenticatedPrincipal

router = APIRouter(prefix="/reviews", tags=["reviews"])


@router.get("/mine", response_model=list[ReviewAssignmentDto])
async def list_my_review_assignments(
    mediator: Mediator = Depends(get_mediator),
    principal: AuthenticatedPrincipal = Depends(require_role("Reviewer")),
) -> list[ReviewAssignmentDto]:
    return await mediator.send(ListMyReviewAssignmentsQuery(reviewer_user_id=principal.object_id))

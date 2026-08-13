from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core.config import Settings, get_settings
from api.dependencies.auth import require_role
from infrastructure.auth.entra_id_jwt_validator import AuthenticatedPrincipal

router = APIRouter(prefix="/admin", tags=["admin"])


class PlatformConfigResponse(BaseModel):
    environment: str
    model_deployment_reasoning: str
    model_deployment_fast: str
    model_deployment_embedding: str
    require_human_approval_for_publish: bool
    audit_retention_days: int


@router.get("/config", response_model=PlatformConfigResponse)
async def get_platform_config(
    _principal: AuthenticatedPrincipal = Depends(require_role("Admin")),
    settings: Settings = Depends(get_settings),
) -> PlatformConfigResponse:
    # Deliberately read-only and non-secret: user/role administration lives in
    # Microsoft Entra ID (this platform is Azure-native and does not
    # reimplement IAM), so there is nothing to mutate here beyond what
    # Entra ID App Roles and PIM already provide.
    return PlatformConfigResponse(
        environment=settings.environment,
        model_deployment_reasoning=settings.model_deployment_reasoning,
        model_deployment_fast=settings.model_deployment_fast,
        model_deployment_embedding=settings.model_deployment_embedding,
        require_human_approval_for_publish=settings.require_human_approval_for_publish,
        audit_retention_days=settings.audit_retention_days,
    )

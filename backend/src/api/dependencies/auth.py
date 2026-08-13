from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.exceptions import UnauthorizedActionError
from infrastructure.auth.entra_id_jwt_validator import AuthenticatedPrincipal

_bearer_scheme = HTTPBearer(auto_error=True)


def get_current_principal(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> AuthenticatedPrincipal:
    container = request.app.state.container
    return container.jwt_validator.validate(credentials.credentials)


def require_role(role: str):
    def _dependency(principal: AuthenticatedPrincipal = Depends(get_current_principal)) -> AuthenticatedPrincipal:
        if role not in principal.roles:
            raise UnauthorizedActionError(f"Principal lacks required role '{role}'")
        return principal

    return _dependency

"""Validates Entra ID (Azure AD) OAuth2 bearer tokens. APIM already validates
JWTs at the gateway (see infrastructure/bicep/modules/apim.bicep), but Zero
Trust means the backend never trusts network position alone — every request
is re-validated here regardless of which network path it arrived on."""

from dataclasses import dataclass

import jwt
from jwt import PyJWKClient

from core.exceptions import UnauthorizedActionError


@dataclass(frozen=True)
class AuthenticatedPrincipal:
    object_id: str
    display_name: str
    roles: list[str]
    tenant_id: str


class EntraIdJwtValidator:
    def __init__(self, tenant_id: str, audience: str) -> None:
        self._tenant_id = tenant_id
        self._audience = audience
        self._issuer = f"https://login.microsoftonline.com/{tenant_id}/v2.0"
        jwks_uri = f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys"
        self._jwk_client = PyJWKClient(jwks_uri, cache_keys=True, lifespan=3600)

    def validate(self, token: str) -> AuthenticatedPrincipal:
        try:
            signing_key = self._jwk_client.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                audience=self._audience,
                issuer=self._issuer,
                options={"require": ["exp", "iat", "aud", "iss"]},
            )
        except jwt.PyJWTError as exc:
            raise UnauthorizedActionError(f"Token validation failed: {exc}") from exc

        return AuthenticatedPrincipal(
            object_id=claims["oid"],
            display_name=claims.get("name", claims.get("preferred_username", "unknown")),
            roles=claims.get("roles", []),
            tenant_id=claims.get("tid", self._tenant_id),
        )

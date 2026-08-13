"""Minimal Microsoft Graph REST client, authenticated as the Functions
user-assigned managed identity's own service principal — Graph application
permissions (Mail.Read, Sites.Selected) are granted directly to that
identity's service principal object (see
infrastructure/scripts/grant-graph-permissions-to-functions-identity.ps1),
not via a separate app registration + client secret. This keeps the
"Managed Identity everywhere, no stored secrets" rule intact even for
Graph API access, which is otherwise the platform's one exception (Graph
doesn't support Managed Identity federation the way Azure Resource Manager
RBAC does — but it DOES support granting application permissions straight
to a managed identity's service principal, which is what that script does).

Deliberately raw httpx calls rather than the `msgraph-sdk` package — the
full SDK is heavy and this ingestion path only needs delta-query + download,
so a thin wrapper keeps the dependency footprint small and the request/
response shape fully visible for debugging."""

import httpx
from azure.identity.aio import ManagedIdentityCredential

_GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"
_GRAPH_SCOPE = "https://graph.microsoft.com/.default"


class GraphClient:
    def __init__(self, client_id: str) -> None:
        self._credential = ManagedIdentityCredential(client_id=client_id)
        self._client = httpx.AsyncClient(base_url=_GRAPH_BASE_URL, timeout=30)

    async def _headers(self) -> dict:
        token = await self._credential.get_token(_GRAPH_SCOPE)
        return {"Authorization": f"Bearer {token.token}"}

    async def get(self, path: str, params: dict | None = None) -> dict:
        response = await self._client.get(path, headers=await self._headers(), params=params)
        response.raise_for_status()
        return response.json()

    async def get_bytes(self, path: str) -> bytes:
        response = await self._client.get(path, headers=await self._headers())
        response.raise_for_status()
        return response.content

    async def patch(self, path: str, body: dict) -> None:
        response = await self._client.patch(path, headers=await self._headers(), json=body)
        response.raise_for_status()

    async def paged_get(self, path: str, params: dict | None = None) -> list[dict]:
        """Follows @odata.nextLink until exhausted. For plain paged
        collections; use delta_query() instead for delta endpoints, since
        this discards the final page's @odata.deltaLink."""
        items, _ = await self._walk_pages(path, params)
        return items

    async def delta_query(self, path: str, params: dict | None = None) -> tuple[list[dict], str | None]:
        """Follows @odata.nextLink across every page of a delta query and
        returns (all changed/new items, the final page's @odata.deltaLink).
        Save the deltaLink and pass it back in as `path` on the next call to
        resume from exactly where this call left off."""
        return await self._walk_pages(path, params)

    async def _walk_pages(self, path: str, params: dict | None) -> tuple[list[dict], str | None]:
        results: list[dict] = []
        delta_link: str | None = None
        next_path: str | None = path
        next_params: dict | None = params
        while next_path:
            page = await self._client.get(
                next_path, headers=await self._headers(), params=next_params
            )
            page.raise_for_status()
            body = page.json()
            results.extend(body.get("value", []))
            delta_link = body.get("@odata.deltaLink", delta_link)
            next_path = body.get("@odata.nextLink")
            next_params = None  # nextLink already contains the full query string
        return results, delta_link

    async def close(self) -> None:
        await self._client.aclose()
        await self._credential.close()

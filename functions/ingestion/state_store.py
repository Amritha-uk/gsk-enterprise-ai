"""Persists Microsoft Graph delta-query checkpoints ("deltaLink") between
Function invocations, so each poll only fetches what changed since last
time rather than re-scanning the whole mailbox/drive. A single small JSON
blob per poller in the `ingestion-state` container — deliberately not
Cosmos, since this is checkpoint bookkeeping for the poller itself, not
platform domain data."""

import json

from azure.core.exceptions import ResourceNotFoundError

from infrastructure.blob_client import BlobClient

_CONTAINER = "ingestion-state"


class DeltaLinkStore:
    def __init__(self, blob_client: BlobClient) -> None:
        self._blobs = blob_client

    async def get(self, poller_name: str) -> str | None:
        try:
            data = await self._blobs.download(_CONTAINER, f"{poller_name}-delta-link.json")
        except ResourceNotFoundError:
            return None
        return json.loads(data)["delta_link"]

    async def save(self, poller_name: str, delta_link: str) -> None:
        await self._blobs.upload(
            container=_CONTAINER,
            blob_name=f"{poller_name}-delta-link.json",
            data=json.dumps({"delta_link": delta_link}).encode("utf-8"),
            content_type="application/json",
        )

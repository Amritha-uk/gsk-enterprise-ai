"""Polls a SharePoint document library (a Drive) via Microsoft Graph delta
query and feeds every new/changed file into the ingestion pipeline. Runs as
a timer-triggered Azure Function (see function_app.py). Requires the
Functions managed identity's service principal to hold the Graph
`Sites.Selected` application permission AND be explicitly granted read
access to the specific site (least-privilege — `Sites.Selected` alone grants
nothing until a site-level grant is also made) — see
infrastructure/scripts/grant-graph-permissions-to-functions-identity.ps1."""

import logging

from graph.client import GraphClient
from ingestion.document_ingestion import IngestionPipeline
from ingestion.state_store import DeltaLinkStore

logger = logging.getLogger(__name__)

_POLLER_NAME = "sharepoint"


async def poll_sharepoint(
    site_id: str,
    drive_id: str,
    graph: GraphClient,
    pipeline: IngestionPipeline,
    state_store: DeltaLinkStore,
) -> int:
    """Returns the number of documents ingested this run."""
    delta_link = await state_store.get(_POLLER_NAME)
    path = delta_link or f"/drives/{drive_id}/root/delta"

    items, new_delta_link = await graph.delta_query(path)

    documents_ingested = 0
    for item in items:
        if item.get("@removed") or "file" not in item or item.get("folder"):
            continue  # deletions and folder entries carry no file content to ingest
        documents_ingested += await _ingest_drive_item(drive_id, item, graph, pipeline)

    if new_delta_link:
        await state_store.save(_POLLER_NAME, new_delta_link)

    logger.info(
        "sharepoint_poll_completed", extra={"site_id": site_id, "documents_ingested": documents_ingested}
    )
    return documents_ingested


async def _ingest_drive_item(drive_id: str, item: dict, graph: GraphClient, pipeline: IngestionPipeline) -> int:
    item_id = item["id"]
    filename = item.get("name", item_id)
    content_type = item.get("file", {}).get("mimeType", "application/octet-stream")

    content_bytes = await graph.get_bytes(f"/drives/{drive_id}/items/{item_id}/content")

    document_ids = await pipeline.ingest(
        filename=filename,
        content_type=content_type,
        data=content_bytes,
        source_channel="sharepoint",
        source_reference=f"drives/{drive_id}/items/{item_id}",
        actor_id="system:sharepoint-ingestion",
        correlation_id=item_id,
    )
    return len(document_ids)

"""Polls a shared mailbox's Inbox via Microsoft Graph delta query and feeds
every new message's body + attachments into the ingestion pipeline. Runs as
a timer-triggered Azure Function (see function_app.py). Requires the
Functions managed identity's service principal to hold the Graph
`Mail.Read` application permission — see
infrastructure/scripts/grant-graph-permissions-to-functions-identity.ps1.

Read-only by design: this never marks messages read/moves/deletes them —
duplicate-ingestion protection is the delta query's job (a message already
seen won't reappear in the next delta), not destructive mailbox mutation."""

import base64
import logging

from graph.client import GraphClient
from ingestion.document_ingestion import IngestionPipeline
from ingestion.state_store import DeltaLinkStore

logger = logging.getLogger(__name__)

_POLLER_NAME = "mailbox"


async def poll_mailbox(
    mailbox_address: str,
    graph: GraphClient,
    pipeline: IngestionPipeline,
    state_store: DeltaLinkStore,
) -> int:
    """Returns the number of documents ingested this run."""
    delta_link = await state_store.get(_POLLER_NAME)
    path = delta_link or f"/users/{mailbox_address}/mailFolders/inbox/messages/delta"

    messages, new_delta_link = await graph.delta_query(path)

    documents_ingested = 0
    for message in messages:
        if message.get("@removed"):
            continue  # a deleted message surfaced by delta query — nothing to ingest
        documents_ingested += await _ingest_message(mailbox_address, message, graph, pipeline)

    if new_delta_link:
        await state_store.save(_POLLER_NAME, new_delta_link)

    logger.info("mailbox_poll_completed", extra={"documents_ingested": documents_ingested})
    return documents_ingested


async def _ingest_message(mailbox_address: str, message: dict, graph: GraphClient, pipeline: IngestionPipeline) -> int:
    message_id = message["id"]
    subject = message.get("subject", "(no subject)")
    correlation_id = message_id

    documents_ingested = 0

    body_content = message.get("body", {}).get("content", "")
    if body_content.strip():
        ids = await pipeline.ingest(
            filename=f"{subject}.eml",
            content_type="message/rfc822",
            data=_build_eml(subject, body_content),
            source_channel="email",
            source_reference=message_id,
            actor_id=f"system:email-ingestion:{mailbox_address}",
            correlation_id=correlation_id,
        )
        documents_ingested += len(ids)

    if message.get("hasAttachments"):
        attachments = await graph.get(f"/users/{mailbox_address}/messages/{message_id}/attachments")
        for attachment in attachments.get("value", []):
            if attachment.get("@odata.type") != "#microsoft.graph.fileAttachment":
                continue
            content_bytes = base64.b64decode(attachment["contentBytes"])
            ids = await pipeline.ingest(
                filename=attachment["name"],
                content_type=attachment.get("contentType", "application/octet-stream"),
                data=content_bytes,
                source_channel="email",
                source_reference=f"{message_id}/attachments/{attachment['id']}",
                actor_id=f"system:email-ingestion:{mailbox_address}",
                correlation_id=correlation_id,
            )
            documents_ingested += len(ids)

    return documents_ingested


def _build_eml(subject: str, html_or_text_body: str) -> bytes:
    return (
        f"Subject: {subject}\r\n"
        f"Content-Type: text/plain; charset=utf-8\r\n\r\n"
        f"{html_or_text_body}"
    ).encode("utf-8")

"""Agents worker entry point — consumes `q-agent-workflow-triggered` (see
infrastructure/bicep/modules/service-bus.bicep), runs the compiled LangGraph
pipeline for each message, persists per-node AgentStep audit records and
WorkflowExecution stage transitions to Cosmos DB (the same documents the
backend API reads), and publishes `q-human-review-required` once a document
reaches Reviewer Preparation. Run with: `python -m worker`
(Container Apps entrypoint — see infrastructure/bicep/modules/container-apps.bicep,
agentsApp, and the Dockerfile CMD)."""

import asyncio
import json
from datetime import datetime, timezone

import httpx
from azure.servicebus import ServiceBusMessage
from azure.servicebus.aio import ServiceBusClient

from config import AgentSettings, get_agent_settings
from core.logging import configure_logging, get_logger
from graph.cosmos_checkpointer import CosmosCheckpointSaver
from graph.workflow_graph import build_workflow_graph
from infrastructure.credential import get_credential
from persistence.cosmos_bridge import CosmosWorkflowBridge
from persistence.cosmos_client_factory import CosmosClientFactory
from state.workflow_state import WorkflowGraphState
from tools.blob_reader import BlobReader
from tools.document_intelligence_tool import DocumentIntelligenceTool

logger = get_logger(__name__)

_TRIGGER_QUEUE = "q-agent-workflow-triggered"
_HUMAN_REVIEW_QUEUE = "q-human-review-required"


async def _extract_source_text(
    document_doc: dict, blob_reader: BlobReader, doc_intel: DocumentIntelligenceTool
) -> str:
    content = await blob_reader.read_blob_uri(document_doc["source_blob_uri"])
    if document_doc.get("content_type", "").startswith("text/"):
        return content.decode("utf-8", errors="replace")
    return await doc_intel.extract_text(content)


async def _process_message(
    payload: dict,
    settings: AgentSettings,
    cosmos_factory: CosmosClientFactory,
    bridge: CosmosWorkflowBridge,
    blob_reader: BlobReader,
    doc_intel: DocumentIntelligenceTool,
    sb_client: ServiceBusClient,
) -> None:
    workflow_id = payload["workflow_id"]
    document_id = payload["document_id"]
    correlation_id = payload.get("correlation_id")

    workflow_doc = await bridge.get_workflow_document(workflow_id)
    if workflow_doc is None:
        logger.error("workflow_document_not_found_skipping", workflow_id=workflow_id)
        return
    thread_id = workflow_doc["thread_id"]

    document_metadata_container = cosmos_factory.container("document-metadata")
    document_doc = await document_metadata_container.read_item(item=document_id, partition_key=document_id)

    source_text = await _extract_source_text(document_doc, blob_reader, doc_intel)

    checkpointer = CosmosCheckpointSaver(cosmos_factory.container("workflow-checkpoints"))
    graph = build_workflow_graph(settings, checkpointer)

    initial_state: WorkflowGraphState = {
        "workflow_id": workflow_id,
        "document_id": document_id,
        "thread_id": thread_id,
        "source_text": source_text,
        "current_stage": "submitted",
    }
    graph_config = {"configurable": {"thread_id": thread_id}}

    node_started_at = datetime.now(timezone.utc)
    final_stage = "failed"
    async for update in graph.astream(initial_state, config=graph_config, stream_mode="updates"):
        for node_name, partial_state in update.items():
            new_stage = partial_state.get("current_stage")
            succeeded = new_stage != "failed"
            output_summary = str(
                partial_state.get("draft_content")
                or partial_state.get("plan")
                or partial_state.get("reviewer_summary")
                or partial_state.get("error")
                or ""
            )
            await bridge.record_agent_step(
                workflow_id=workflow_id,
                stage=new_stage or node_name,
                agent_name=node_name,
                started_at=node_started_at,
                output_summary=output_summary,
                succeeded=succeeded,
                error_message=partial_state.get("error"),
            )
            if new_stage:
                await bridge.advance_stage(workflow_id, new_stage, partial_state.get("risk_level"))
                final_stage = new_stage
            node_started_at = datetime.now(timezone.utc)

    logger.info("workflow_graph_completed", workflow_id=workflow_id, final_stage=final_stage)

    if final_stage == "human_approval_pending":
        # Service Bus queue is the durable record a reviewer's client can poll;
        # the Logic App call below is a best-effort side notification (Teams/
        # email) and must never fail the workflow if it errors or times out.
        async with sb_client.get_queue_sender(_HUMAN_REVIEW_QUEUE) as sender:
            await sender.send_messages(
                ServiceBusMessage(
                    json.dumps({"workflow_id": workflow_id, "document_id": document_id}),
                    content_type="application/json",
                    correlation_id=correlation_id,
                )
            )
        await _notify_reviewers_best_effort(settings, workflow_id, document_id)


async def _notify_reviewers_best_effort(settings: AgentSettings, workflow_id: str, document_id: str) -> None:
    if not settings.reviewer_notification_webhook_url:
        return
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                settings.reviewer_notification_webhook_url,
                json={"workflow_id": workflow_id, "document_id": document_id},
            )
    except httpx.HTTPError:
        logger.warning("reviewer_notification_failed", workflow_id=workflow_id, exc_info=True)


async def run_worker() -> None:
    settings = get_agent_settings()
    configure_logging(settings.service_name, settings.applicationinsights_connection_string)
    logger.info("agents_worker_starting", environment=settings.environment)

    cosmos_factory = CosmosClientFactory(
        settings.azure_cosmos_endpoint, settings.azure_cosmos_database, settings.azure_client_id
    )
    bridge = CosmosWorkflowBridge(
        cosmos_factory.container("workflow-executions"), cosmos_factory.container("agent-executions")
    )
    blob_reader = BlobReader(settings.azure_storage_account_url, settings.azure_client_id)
    doc_intel = DocumentIntelligenceTool(
        settings.azure_document_intelligence_endpoint or "", settings.azure_client_id
    )

    fully_qualified_namespace = (
        settings.azure_service_bus_namespace
        if "." in settings.azure_service_bus_namespace
        else f"{settings.azure_service_bus_namespace}.servicebus.windows.net"
    )
    sb_client = ServiceBusClient(
        fully_qualified_namespace=fully_qualified_namespace,
        credential=get_credential(settings.azure_client_id),
    )

    try:
        async with sb_client.get_queue_receiver(_TRIGGER_QUEUE, max_wait_time=30) as receiver:
            logger.info("agents_worker_listening", queue=_TRIGGER_QUEUE)
            async for message in receiver:
                try:
                    payload = json.loads(str(message))
                    await _process_message(
                        payload, settings, cosmos_factory, bridge, blob_reader, doc_intel, sb_client
                    )
                    await receiver.complete_message(message)
                except Exception:
                    logger.error("workflow_processing_failed", exc_info=True)
                    await receiver.dead_letter_message(
                        message, reason="processing_error", error_description="see agent worker logs"
                    )
    finally:
        await sb_client.close()
        await doc_intel.close()
        await blob_reader.close()
        await cosmos_factory.close()


if __name__ == "__main__":
    asyncio.run(run_worker())

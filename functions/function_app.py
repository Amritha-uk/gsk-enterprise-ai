"""Azure Functions app (Python v2 programming model) — two timer-triggered
pollers feeding the shared IngestionPipeline. See
docs/architecture/ingestion.md for the full multi-channel intake design.

Clients are constructed lazily and cached at module scope: the Functions
Python worker reuses the process across invocations when it can (same as
Container Apps keeping connections warm), so paying the client-construction
cost once per cold start rather than per invocation matters here."""

import logging

import azure.functions as func

from config import get_settings
from graph.client import GraphClient
from infrastructure.blob_client import BlobClient
from infrastructure.cosmos_client import CosmosClientFactory
from infrastructure.document_intelligence_client import DocumentIntelligenceClient
from infrastructure.service_bus_client import ServiceBusPublisher
from ingestion.document_ingestion import IngestionPipeline
from ingestion.mailbox_poller import poll_mailbox
from ingestion.sharepoint_poller import poll_sharepoint
from ingestion.state_store import DeltaLinkStore

app = func.FunctionApp()
logger = logging.getLogger(__name__)

_clients: dict = {}


def _get_clients():
    if not _clients:
        settings = get_settings()
        blob_client = BlobClient(settings.azure_storage_account_url, settings.azure_client_id)
        cosmos_factory = CosmosClientFactory(
            settings.azure_cosmos_endpoint, settings.azure_cosmos_database, settings.azure_client_id
        )
        doc_intelligence = DocumentIntelligenceClient(
            settings.azure_document_intelligence_endpoint, settings.azure_client_id
        )
        service_bus = ServiceBusPublisher(settings.azure_service_bus_namespace, settings.azure_client_id)
        _clients.update(
            settings=settings,
            graph=GraphClient(settings.azure_client_id),
            pipeline=IngestionPipeline(blob_client, cosmos_factory, doc_intelligence, service_bus),
            state_store=DeltaLinkStore(blob_client),
        )
    return _clients


@app.timer_trigger(schedule="0 */5 * * * *", arg_name="timer", run_on_startup=False, use_monitor=True)
async def mailbox_poller_timer(timer: func.TimerRequest) -> None:
    """Every 5 minutes. Schedule is a standard NCRONTAB expression:
    second minute hour day month day-of-week."""
    clients = _get_clients()
    settings = clients["settings"]
    if not settings.graph_mailbox_address:
        logger.info("mailbox_poller_skipped_not_configured")
        return

    count = await poll_mailbox(
        settings.graph_mailbox_address, clients["graph"], clients["pipeline"], clients["state_store"]
    )
    logger.info("mailbox_poller_run_completed", extra={"documents_ingested": count})


@app.timer_trigger(schedule="0 */15 * * * *", arg_name="timer", run_on_startup=False, use_monitor=True)
async def sharepoint_poller_timer(timer: func.TimerRequest) -> None:
    """Every 15 minutes."""
    clients = _get_clients()
    settings = clients["settings"]
    if not settings.graph_sharepoint_site_id or not settings.graph_sharepoint_drive_id:
        logger.info("sharepoint_poller_skipped_not_configured")
        return

    count = await poll_sharepoint(
        settings.graph_sharepoint_site_id,
        settings.graph_sharepoint_drive_id,
        clients["graph"],
        clients["pipeline"],
        clients["state_store"],
    )
    logger.info("sharepoint_poller_run_completed", extra={"documents_ingested": count})

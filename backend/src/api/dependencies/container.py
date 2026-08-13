"""Composition root — the only place concrete infrastructure classes are
constructed and wired to application-layer ports. Built once at app startup
(see api/main.py lifespan) and torn down on shutdown."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncEngine

from application.commands.record_human_approval import (
    PublishDocumentCommand,
    RecordHumanApprovalCommand,
    RejectWorkflowCommand,
)
from application.commands.start_workflow import StartWorkflowCommand
from application.commands.upload_document import UploadDocumentCommand
from application.handlers.audit_handlers import GetAuditTrailHandler
from application.handlers.chat_handlers import AskChatQuestionHandler
from application.handlers.document_handlers import GetDocumentHandler, UploadDocumentHandler
from application.handlers.evaluation_handlers import GetEvaluationSummaryHandler
from application.handlers.workflow_handlers import (
    GetWorkflowStatusHandler,
    ListPendingReviewsHandler,
    PublishDocumentHandler,
    RecordHumanApprovalHandler,
    RejectWorkflowHandler,
    StartWorkflowHandler,
)
from application.handlers.review_assignment_handlers import ListMyReviewAssignmentsHandler
from application.mediator import Mediator
from application.queries.chat_query import AskChatQuestionQuery
from application.queries.get_document import GetDocumentQuery
from application.queries.get_evaluation_summary import GetEvaluationSummaryQuery
from application.queries.get_workflow_status import (
    GetAuditTrailQuery,
    GetWorkflowStatusQuery,
    ListPendingReviewsQuery,
)
from application.queries.list_my_review_assignments import ListMyReviewAssignmentsQuery
from core.config import Settings
from infrastructure.auth.entra_id_jwt_validator import EntraIdJwtValidator
from infrastructure.azure.ai_search_client import AzureAiSearchClient
from infrastructure.azure.blob_storage_client import AzureBlobStorageClient
from infrastructure.azure.document_intelligence_client import DocumentIntelligenceClient
from infrastructure.azure.key_vault_client import KeyVaultClient
from infrastructure.azure.openai_client import AzureOpenAiClient
from infrastructure.messaging.event_grid_publisher import AzureEventGridPublisher
from infrastructure.messaging.service_bus_publisher import AzureServiceBusPublisher
from infrastructure.persistence.cosmos_audit_repository import CosmosAuditRepository
from infrastructure.persistence.cosmos_client_factory import CosmosClientFactory
from infrastructure.persistence.cosmos_document_repository import CosmosDocumentRepository
from infrastructure.persistence.cosmos_evaluation_repository import CosmosEvaluationRepository
from infrastructure.persistence.cosmos_workflow_repository import CosmosWorkflowRepository
from infrastructure.persistence.postgres.base import create_postgres_engine, create_session_factory
from infrastructure.persistence.postgres.review_assignment_repository import (
    PostgresReviewAssignmentRepository,
)


@dataclass
class Container:
    settings: Settings
    mediator: Mediator
    jwt_validator: EntraIdJwtValidator
    key_vault: KeyVaultClient
    blob_storage: AzureBlobStorageClient
    ai_search: AzureAiSearchClient
    document_intelligence: DocumentIntelligenceClient
    openai_client: AzureOpenAiClient
    service_bus: AzureServiceBusPublisher
    event_grid: AzureEventGridPublisher
    cosmos_factory: CosmosClientFactory
    postgres_engine: AsyncEngine

    async def close(self) -> None:
        await self.key_vault.close()
        await self.blob_storage.close()
        await self.ai_search.close()
        await self.document_intelligence.close()
        await self.openai_client.close()
        await self.service_bus.close()
        await self.event_grid.close()
        await self.cosmos_factory.close()
        await self.postgres_engine.dispose()


def build_container(settings: Settings) -> Container:
    cosmos_factory = CosmosClientFactory(
        endpoint=settings.azure_cosmos_endpoint,
        database_name=settings.azure_cosmos_database,
        client_id=settings.azure_client_id,
    )
    document_repo = CosmosDocumentRepository(cosmos_factory)
    workflow_repo = CosmosWorkflowRepository(cosmos_factory)
    audit_repo = CosmosAuditRepository(cosmos_factory)
    evaluation_repo = CosmosEvaluationRepository(cosmos_factory)

    blob_storage = AzureBlobStorageClient(settings.azure_storage_account_url, settings.azure_client_id)
    service_bus = AzureServiceBusPublisher(settings.azure_service_bus_namespace, settings.azure_client_id)
    event_grid = AzureEventGridPublisher(settings.azure_event_grid_topic_endpoint, settings.azure_client_id)
    ai_search = AzureAiSearchClient(settings.azure_ai_search_endpoint, settings.azure_client_id)
    openai_client = AzureOpenAiClient(
        settings.azure_openai_endpoint, settings.azure_openai_api_version, settings.azure_client_id
    )
    document_intelligence = DocumentIntelligenceClient(
        settings.azure_document_intelligence_endpoint or "", settings.azure_client_id
    )
    key_vault = KeyVaultClient(settings.azure_key_vault_uri, settings.azure_client_id)

    postgres_engine = create_postgres_engine(
        host=settings.azure_postgres_host or "",
        database=settings.azure_postgres_database,
        aad_username=settings.azure_postgres_aad_username,
        client_id=settings.azure_client_id,
    )
    postgres_session_factory = create_session_factory(postgres_engine)
    review_assignment_repo = PostgresReviewAssignmentRepository(postgres_session_factory)

    jwt_validator = EntraIdJwtValidator(
        tenant_id=settings.azure_tenant_id or "", audience=settings.api_audience_client_id or ""
    )

    mediator = Mediator()

    upload_handler = UploadDocumentHandler(document_repo, blob_storage, service_bus, audit_repo)
    get_document_handler = GetDocumentHandler(document_repo)
    start_workflow_handler = StartWorkflowHandler(workflow_repo, document_repo, service_bus, audit_repo)
    approve_handler = RecordHumanApprovalHandler(workflow_repo, event_grid, audit_repo)
    reject_handler = RejectWorkflowHandler(workflow_repo, event_grid, audit_repo)
    publish_handler = PublishDocumentHandler(workflow_repo, document_repo, event_grid, service_bus, audit_repo)
    get_workflow_handler = GetWorkflowStatusHandler(workflow_repo)
    list_pending_handler = ListPendingReviewsHandler(workflow_repo)
    audit_trail_handler = GetAuditTrailHandler(audit_repo)
    list_my_assignments_handler = ListMyReviewAssignmentsHandler(review_assignment_repo)
    ask_chat_handler = AskChatQuestionHandler(ai_search, openai_client, settings)
    evaluation_summary_handler = GetEvaluationSummaryHandler(evaluation_repo)

    mediator.register(UploadDocumentCommand, upload_handler.handle)
    mediator.register(GetDocumentQuery, get_document_handler.handle)
    mediator.register(StartWorkflowCommand, start_workflow_handler.handle)
    mediator.register(RecordHumanApprovalCommand, approve_handler.handle)
    mediator.register(RejectWorkflowCommand, reject_handler.handle)
    mediator.register(PublishDocumentCommand, publish_handler.handle)
    mediator.register(GetWorkflowStatusQuery, get_workflow_handler.handle)
    mediator.register(ListPendingReviewsQuery, list_pending_handler.handle)
    mediator.register(GetAuditTrailQuery, audit_trail_handler.handle)
    mediator.register(ListMyReviewAssignmentsQuery, list_my_assignments_handler.handle)
    mediator.register(AskChatQuestionQuery, ask_chat_handler.handle)
    mediator.register(GetEvaluationSummaryQuery, evaluation_summary_handler.handle)

    return Container(
        settings=settings,
        mediator=mediator,
        jwt_validator=jwt_validator,
        key_vault=key_vault,
        blob_storage=blob_storage,
        ai_search=ai_search,
        document_intelligence=document_intelligence,
        openai_client=openai_client,
        service_bus=service_bus,
        event_grid=event_grid,
        cosmos_factory=cosmos_factory,
        postgres_engine=postgres_engine,
    )

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "dev"
    service_name: str = "gsk-eaip-agents"

    azure_client_id: str | None = None
    azure_cosmos_endpoint: str
    azure_cosmos_database: str = "gsk-eaip"
    azure_openai_endpoint: str
    azure_openai_api_version: str = "2024-10-21"
    azure_ai_search_endpoint: str
    azure_ai_search_index: str = "regulatory-documents"
    azure_document_intelligence_endpoint: str | None = None
    azure_service_bus_namespace: str
    azure_storage_account_url: str
    reviewer_notification_webhook_url: str | None = None

    model_deployment_reasoning: str = "gpt-4o"
    model_deployment_fast: str = "gpt-4o-mini"
    model_deployment_embedding: str = "text-embedding-3-large"

    applicationinsights_connection_string: str | None = None

    # Compliance gates a document must pass before reaching Human Approval.
    compliance_rules: list[str] = [
        "no_unapproved_claims",
        "cites_source_evidence",
        "no_pii_leakage",
        "matches_regulatory_template",
    ]
    high_risk_verification_confidence_threshold: float = 0.85


@lru_cache
def get_agent_settings() -> AgentSettings:
    return AgentSettings()  # type: ignore[call-arg]

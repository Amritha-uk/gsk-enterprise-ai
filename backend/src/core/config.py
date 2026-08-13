"""Application settings, sourced from environment variables injected by the
Container Apps deployment (see infrastructure/bicep/modules/container-apps.bicep).
Secrets never live in env vars directly — only resource *endpoints* do; actual
secrets are fetched at runtime from Key Vault via Managed Identity."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "dev"
    service_name: str = "gsk-eaip-backend"
    api_v1_prefix: str = "/api/v1"

    # Identity
    azure_client_id: str | None = None  # user-assigned managed identity client ID
    azure_tenant_id: str | None = None
    api_audience_client_id: str | None = None

    # Azure resource endpoints (no secrets — access is via Managed Identity/RBAC)
    azure_key_vault_uri: str
    azure_cosmos_endpoint: str
    azure_cosmos_database: str = "gsk-eaip"
    azure_openai_endpoint: str
    azure_openai_api_version: str = "2024-10-21"
    azure_ai_search_endpoint: str
    azure_document_intelligence_endpoint: str | None = None
    azure_service_bus_namespace: str
    azure_event_grid_topic_endpoint: str
    azure_storage_account_url: str
    azure_postgres_host: str | None = None
    azure_postgres_database: str = "gsk_eaip"
    azure_postgres_aad_username: str = "gsk-eaip-backend"
    azure_redis_host: str | None = None

    # Model deployment names (must match ai-foundry.bicep modelDeployments)
    model_deployment_reasoning: str = "gpt-4o"
    model_deployment_fast: str = "gpt-4o-mini"
    model_deployment_embedding: str = "text-embedding-3-large"

    # Observability
    applicationinsights_connection_string: str | None = None

    # GxP / compliance
    require_human_approval_for_publish: bool = True
    audit_retention_days: int = 2557  # 7 years

    cors_allowed_origins: list[str] = []

    @property
    def is_production(self) -> bool:
        return self.environment == "prod"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

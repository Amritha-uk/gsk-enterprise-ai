from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class IngestionSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    azure_client_id: str
    azure_cosmos_endpoint: str
    azure_cosmos_database: str = "gsk-eaip"
    azure_storage_account_url: str
    azure_service_bus_namespace: str
    azure_document_intelligence_endpoint: str

    # Mailbox poller
    graph_mailbox_address: str | None = None

    # SharePoint poller
    graph_sharepoint_site_id: str | None = None
    graph_sharepoint_drive_id: str | None = None


@lru_cache
def get_settings() -> IngestionSettings:
    return IngestionSettings()  # type: ignore[call-arg]

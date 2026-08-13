"""Single source of truth for Azure credential acquisition. Production and
CI always use the user-assigned Managed Identity (AZURE_CLIENT_ID env var,
injected by container-apps.bicep); local development falls back through
DefaultAzureCredential's chain (Azure CLI / VS Code login) — never a
client-secret or shared-key credential, per the platform's Zero Trust rule."""

from functools import lru_cache

from azure.identity import DefaultAzureCredential as SyncDefaultAzureCredential
from azure.identity import ManagedIdentityCredential as SyncManagedIdentityCredential
from azure.identity.aio import DefaultAzureCredential, ManagedIdentityCredential


@lru_cache
def get_credential(client_id: str | None):
    """Async credential — used by every azure-sdk `.aio` client (Cosmos,
    Blob, Search, OpenAI, Service Bus, Event Grid, Document Intelligence)."""
    if client_id:
        return ManagedIdentityCredential(client_id=client_id)
    return DefaultAzureCredential()


@lru_cache
def get_sync_credential(client_id: str | None):
    """Sync credential — required inside SQLAlchemy's `do_connect` event
    hook (infrastructure/persistence/postgres/base.py), which is a blocking
    callback and must not await an async credential."""
    if client_id:
        return SyncManagedIdentityCredential(client_id=client_id)
    return SyncDefaultAzureCredential()

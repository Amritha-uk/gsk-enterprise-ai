"""Credential factory for the agents worker — mirrors
backend/src/infrastructure/azure/credential.py. Duplicated rather than
imported because agents/ and backend/ are independently built, deployed, and
versioned Container Apps images; sharing this one file isn't worth a
cross-service package dependency."""

from functools import lru_cache

from azure.identity import DefaultAzureCredential as SyncDefaultAzureCredential
from azure.identity import ManagedIdentityCredential as SyncManagedIdentityCredential
from azure.identity.aio import DefaultAzureCredential, ManagedIdentityCredential


@lru_cache
def get_credential(client_id: str | None):
    if client_id:
        return ManagedIdentityCredential(client_id=client_id)
    return DefaultAzureCredential()


@lru_cache
def get_sync_credential(client_id: str | None):
    if client_id:
        return SyncManagedIdentityCredential(client_id=client_id)
    return SyncDefaultAzureCredential()

"""Mirrors backend/src/infrastructure/azure/credential.py and
agents/src/infrastructure/credential.py — duplicated rather than shared
because functions/, backend/, and agents/ are three independently deployed
Azure compute units (Functions app vs two Container Apps)."""

from functools import lru_cache

from azure.identity.aio import ManagedIdentityCredential


@lru_cache
def get_credential(client_id: str) -> ManagedIdentityCredential:
    return ManagedIdentityCredential(client_id=client_id)

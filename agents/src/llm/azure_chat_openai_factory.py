"""Builds Managed-Identity-authenticated AzureChatOpenAI instances for each
agent node. Two deployments are used deliberately: `gpt-4o` for reasoning-
heavy nodes (Drafting, Compliance, Risk Assessment) and `gpt-4o-mini` for
cheaper structured nodes (Supervisor routing, Planner) — see
infrastructure/bicep/modules/ai-foundry.bicep for the deployed models."""

from azure.identity import get_bearer_token_provider
from langchain_openai import AzureChatOpenAI

from infrastructure.credential import get_sync_credential

_COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"


def build_chat_model(
    endpoint: str,
    api_version: str,
    deployment: str,
    client_id: str | None,
    temperature: float = 0.2,
) -> AzureChatOpenAI:
    credential = get_sync_credential(client_id)
    token_provider = get_bearer_token_provider(credential, _COGNITIVE_SERVICES_SCOPE)
    return AzureChatOpenAI(
        azure_endpoint=endpoint,
        api_version=api_version,
        azure_deployment=deployment,
        azure_ad_token_provider=token_provider,
        temperature=temperature,
        timeout=60,
        max_retries=3,
    )

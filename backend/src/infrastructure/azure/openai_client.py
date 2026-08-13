"""Azure OpenAI client (via Azure AI Foundry deployments). Auth is Entra ID
token (Managed Identity) exchanged for a bearer token scoped to Cognitive
Services — `disableLocalAuth: true` on the account means API keys don't
exist, so this is the only way in."""

from azure.identity.aio import get_bearer_token_provider
from openai import AsyncAzureOpenAI

from application.interfaces.llm_client import LlmClient, LlmCompletion
from infrastructure.azure.credential import get_credential

_COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"


class AzureOpenAiClient(LlmClient):
    def __init__(self, endpoint: str, api_version: str, client_id: str | None) -> None:
        credential = get_credential(client_id)
        token_provider = get_bearer_token_provider(credential, _COGNITIVE_SERVICES_SCOPE)
        self._client = AsyncAzureOpenAI(
            azure_endpoint=endpoint,
            api_version=api_version,
            azure_ad_token_provider=token_provider,
        )

    async def complete(
        self,
        deployment: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        response_format_json: bool = False,
    ) -> LlmCompletion:
        kwargs: dict = {
            "model": deployment,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format_json:
            kwargs["response_format"] = {"type": "json_object"}

        response = await self._client.chat.completions.create(**kwargs)
        choice = response.choices[0]
        usage = response.usage
        return LlmCompletion(
            content=choice.message.content or "",
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            model=response.model,
            finish_reason=choice.finish_reason or "unknown",
        )

    async def embed(self, deployment: str, text: str) -> list[float]:
        response = await self._client.embeddings.create(model=deployment, input=text)
        return list(response.data[0].embedding)

    async def close(self) -> None:
        await self._client.close()

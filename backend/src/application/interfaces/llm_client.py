from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LlmCompletion:
    content: str
    prompt_tokens: int
    completion_tokens: int
    model: str
    finish_reason: str


class LlmClient(ABC):
    """Port over Azure OpenAI (via Azure AI Foundry) — see
    infrastructure/azure/openai_client.py. Agents depend on this, never on
    the `openai` SDK directly, so evaluation/mocking stays trivial in tests."""

    @abstractmethod
    async def complete(
        self,
        deployment: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        response_format_json: bool = False,
    ) -> LlmCompletion: ...

    @abstractmethod
    async def embed(self, deployment: str, text: str) -> list[float]: ...

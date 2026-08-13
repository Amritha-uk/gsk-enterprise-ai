"""Fake chat model for testing agent nodes without calling Azure OpenAI.
Implements just enough of langchain_core.language_models.BaseChatModel's
surface area (`.bind()`, `.ainvoke()`) for the node code paths that use it."""

from dataclasses import dataclass


@dataclass
class _FakeResponse:
    content: str


class FakeChatModel:
    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[list] = []

    def bind(self, **_kwargs) -> "FakeChatModel":
        return self

    async def ainvoke(self, messages: list) -> _FakeResponse:
        self.calls.append(messages)
        if not self._responses:
            raise AssertionError("FakeChatModel ran out of scripted responses")
        return _FakeResponse(content=self._responses.pop(0))

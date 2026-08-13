from dataclasses import dataclass


@dataclass(frozen=True)
class AskChatQuestionQuery:
    question: str
    asked_by: str
    correlation_id: str | None = None

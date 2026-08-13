from dataclasses import dataclass, field


@dataclass(frozen=True)
class ChatCitationDto:
    document_id: str
    source_uri: str
    score: float


@dataclass(frozen=True)
class ChatAnswerDto:
    answer: str
    citations: list[ChatCitationDto] = field(default_factory=list)

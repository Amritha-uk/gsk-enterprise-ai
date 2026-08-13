"""EvaluationRun — a scored run of the RAG/LLM-as-judge evaluation pipeline
(see docs/architecture and tests/ RAG evaluation harness). Persisted to the
`evaluation-results` Cosmos container so the Evaluation Dashboard screen can
show trend lines without re-running evaluations on every page load."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class EvaluationRun:
    run_id: str = field(default_factory=lambda: str(uuid4()))
    suite_name: str = ""  # e.g. "rag-groundedness", "compliance-accuracy"
    executed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    model_deployment: str = ""
    sample_count: int = 0
    pass_count: int = 0
    metrics: dict[str, float] = field(default_factory=dict)  # e.g. {"groundedness": 0.94, "relevance": 0.91}
    triggered_by: str = "ci-pipeline"

    @property
    def pass_rate(self) -> float:
        return self.pass_count / self.sample_count if self.sample_count else 0.0

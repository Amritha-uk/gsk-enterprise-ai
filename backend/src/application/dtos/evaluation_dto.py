from dataclasses import dataclass, field


@dataclass(frozen=True)
class EvaluationRunDto:
    run_id: str
    suite_name: str
    executed_at: str
    model_deployment: str
    sample_count: int
    pass_count: int
    pass_rate: float
    metrics: dict[str, float]
    triggered_by: str


@dataclass(frozen=True)
class EvaluationSummaryDto:
    runs: list[EvaluationRunDto] = field(default_factory=list)
    overall_pass_rate: float = 0.0

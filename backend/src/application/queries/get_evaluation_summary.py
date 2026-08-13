from dataclasses import dataclass


@dataclass(frozen=True)
class GetEvaluationSummaryQuery:
    suite_name: str | None = None
    limit: int = 20

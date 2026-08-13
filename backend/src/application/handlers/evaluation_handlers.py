from application.dtos.evaluation_dto import EvaluationRunDto, EvaluationSummaryDto
from application.queries.get_evaluation_summary import GetEvaluationSummaryQuery
from domain.repositories.evaluation_repository import EvaluationRepository


class GetEvaluationSummaryHandler:
    def __init__(self, evaluation_repository: EvaluationRepository) -> None:
        self._evaluations = evaluation_repository

    async def handle(self, query: GetEvaluationSummaryQuery) -> EvaluationSummaryDto:
        runs = await self._evaluations.list_recent(query.suite_name, query.limit)
        run_dtos = [
            EvaluationRunDto(
                run_id=r.run_id,
                suite_name=r.suite_name,
                executed_at=r.executed_at.isoformat(),
                model_deployment=r.model_deployment,
                sample_count=r.sample_count,
                pass_count=r.pass_count,
                pass_rate=r.pass_rate,
                metrics=r.metrics,
                triggered_by=r.triggered_by,
            )
            for r in runs
        ]
        total_samples = sum(r.sample_count for r in runs)
        total_passed = sum(r.pass_count for r in runs)
        overall_pass_rate = total_passed / total_samples if total_samples else 0.0
        return EvaluationSummaryDto(runs=run_dtos, overall_pass_rate=overall_pass_rate)

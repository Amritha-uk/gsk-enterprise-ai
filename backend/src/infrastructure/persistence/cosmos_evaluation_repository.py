from datetime import datetime

from domain.entities.evaluation_run import EvaluationRun
from domain.repositories.evaluation_repository import EvaluationRepository
from infrastructure.persistence.cosmos_client_factory import CosmosClientFactory

_CONTAINER = "evaluation-results"


def _to_item(run: EvaluationRun) -> dict:
    return {
        "id": run.run_id,
        "run_id": run.run_id,
        "suite_name": run.suite_name,
        "executed_at": run.executed_at.isoformat(),
        "model_deployment": run.model_deployment,
        "sample_count": run.sample_count,
        "pass_count": run.pass_count,
        "metrics": run.metrics,
        "triggered_by": run.triggered_by,
    }


def _from_item(item: dict) -> EvaluationRun:
    return EvaluationRun(
        run_id=item["run_id"],
        suite_name=item["suite_name"],
        executed_at=datetime.fromisoformat(item["executed_at"]),
        model_deployment=item.get("model_deployment", ""),
        sample_count=item.get("sample_count", 0),
        pass_count=item.get("pass_count", 0),
        metrics=item.get("metrics", {}),
        triggered_by=item.get("triggered_by", "ci-pipeline"),
    )


class CosmosEvaluationRepository(EvaluationRepository):
    def __init__(self, factory: CosmosClientFactory) -> None:
        self._container = factory.container(_CONTAINER)

    async def save(self, run: EvaluationRun) -> None:
        await self._container.upsert_item(_to_item(run))

    async def list_recent(self, suite_name: str | None = None, limit: int = 20) -> list[EvaluationRun]:
        if suite_name:
            query = (
                "SELECT TOP @limit * FROM c WHERE c.suite_name = @suite "
                "ORDER BY c.executed_at DESC"
            )
            params = [{"name": "@limit", "value": limit}, {"name": "@suite", "value": suite_name}]
        else:
            query = "SELECT TOP @limit * FROM c ORDER BY c.executed_at DESC"
            params = [{"name": "@limit", "value": limit}]
        items = self._container.query_items(query=query, parameters=params)
        return [_from_item(item) async for item in items]

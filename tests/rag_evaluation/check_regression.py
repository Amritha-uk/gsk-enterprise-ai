"""Gates the CI/CD pipeline on evaluation quality — reads the most recent
EvaluationRun for a suite from Cosmos DB and fails (exit 1) if its pass rate
is below --min-pass-rate. Run after rag_evaluation.run_suite has written a
fresh result (see .github/workflows/ci-cd.yml stage 9)."""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend" / "src"))

from core.config import get_settings  # noqa: E402
from infrastructure.persistence.cosmos_client_factory import CosmosClientFactory  # noqa: E402
from infrastructure.persistence.cosmos_evaluation_repository import CosmosEvaluationRepository  # noqa: E402


async def check_regression(suite_name: str, min_pass_rate: float) -> bool:
    settings = get_settings()
    cosmos_factory = CosmosClientFactory(
        settings.azure_cosmos_endpoint, settings.azure_cosmos_database, settings.azure_client_id
    )
    repo = CosmosEvaluationRepository(cosmos_factory)
    runs = await repo.list_recent(suite_name=suite_name, limit=1)
    await cosmos_factory.close()

    if not runs:
        print(f"No evaluation runs found for suite '{suite_name}' — nothing to check.", file=sys.stderr)
        return False

    latest = runs[0]
    print(f"Latest run {latest.run_id}: pass_rate={latest.pass_rate:.1%} (threshold={min_pass_rate:.1%})")
    return latest.pass_rate >= min_pass_rate


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite-name", default="rag-groundedness")
    parser.add_argument("--min-pass-rate", type=float, required=True)
    args = parser.parse_args()

    passed = asyncio.run(check_regression(args.suite_name, args.min_pass_rate))
    if not passed:
        print("Evaluation pass rate below threshold — failing pipeline.", file=sys.stderr)
        sys.exit(1)
    print("Evaluation pass rate meets threshold.")

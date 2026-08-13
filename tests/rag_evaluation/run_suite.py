"""RAG groundedness + LLM-as-judge evaluation suite — CI/CD stage 9 (see
.github/workflows/ci-cd.yml). Calls the real Azure AI Search index and Azure
OpenAI deployments directly (via the backend's own infrastructure clients,
authenticated with the CI pipeline's federated Azure identity) rather than
going through the authenticated HTTP API — this suite is testing model/
retrieval quality, not the API's auth layer (see tests/e2e/smoke_test.py for
that). Writes results to Cosmos DB via CosmosEvaluationRepository so the
Evaluation Dashboard screen can display trend lines across runs.

Usage: python -m rag_evaluation.run_suite --suite-name rag-groundedness --write-results
"""

import argparse
import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend" / "src"))

from core.config import get_settings  # noqa: E402
from domain.entities.evaluation_run import EvaluationRun  # noqa: E402
from infrastructure.azure.ai_search_client import AzureAiSearchClient  # noqa: E402
from infrastructure.azure.openai_client import AzureOpenAiClient  # noqa: E402
from infrastructure.persistence.cosmos_client_factory import CosmosClientFactory  # noqa: E402
from infrastructure.persistence.cosmos_evaluation_repository import CosmosEvaluationRepository  # noqa: E402

_JUDGE_SYSTEM_PROMPT = (Path(__file__).parent.parent.parent / "prompts" / "evaluation" / "judge_prompt.md").read_text(
    encoding="utf-8"
).strip()


async def _evaluate_case(case: dict, ai_search, llm, settings) -> dict:
    query_vector = await llm.embed(settings.model_deployment_embedding, case["question"])
    results = await ai_search.hybrid_search(
        index_name="regulatory-documents", query_text=case["question"], query_vector=query_vector, top_k=6
    )
    evidence_block = "\n\n".join(f"[{r.document_id}]: {r.content[:800]}" for r in results) or "NO EVIDENCE FOUND"

    answer = await llm.complete(
        deployment=settings.model_deployment_fast,
        system_prompt="Answer using only the evidence provided. Cite sources as [source: id].",
        user_prompt=f"EVIDENCE:\n{evidence_block}\n\nQUESTION:\n{case['question']}",
        temperature=0.0,
    )

    judge_response = await llm.complete(
        deployment=settings.model_deployment_reasoning,
        system_prompt=_JUDGE_SYSTEM_PROMPT,
        user_prompt=f"QUESTION: {case['question']}\n\nEVIDENCE:\n{evidence_block}\n\nANSWER:\n{answer.content}",
        temperature=0.0,
        response_format_json=True,
    )

    try:
        judged = json.loads(judge_response.content)
    except json.JSONDecodeError:
        judged = {"groundedness": 0.0, "relevance": 0.0, "passed": False}

    return {"case_id": case["id"], **judged}


async def run_suite(suite_name: str, write_results: bool) -> dict:
    settings = get_settings()
    dataset = json.loads((Path(__file__).parent / "dataset.json").read_text())

    ai_search = AzureAiSearchClient(settings.azure_ai_search_endpoint, settings.azure_client_id)
    llm = AzureOpenAiClient(settings.azure_openai_endpoint, settings.azure_openai_api_version, settings.azure_client_id)

    results = []
    for case in dataset["cases"]:
        result = await _evaluate_case(case, ai_search, llm, settings)
        results.append(result)
        print(f"  {result['case_id']}: passed={result['passed']} groundedness={result['groundedness']:.2f}")

    pass_count = sum(1 for r in results if r["passed"])
    avg_groundedness = sum(r["groundedness"] for r in results) / len(results)
    avg_relevance = sum(r["relevance"] for r in results) / len(results)

    run = EvaluationRun(
        suite_name=suite_name,
        executed_at=datetime.now(timezone.utc),
        model_deployment=settings.model_deployment_fast,
        sample_count=len(results),
        pass_count=pass_count,
        metrics={"groundedness": avg_groundedness, "relevance": avg_relevance},
        triggered_by=os.environ.get("GITHUB_ACTOR", "ci-pipeline"),
    )

    if write_results:
        cosmos_factory = CosmosClientFactory(
            settings.azure_cosmos_endpoint, settings.azure_cosmos_database, settings.azure_client_id
        )
        await CosmosEvaluationRepository(cosmos_factory).save(run)
        await cosmos_factory.close()

    await ai_search.close()
    await llm.close()

    print(f"\nSuite '{suite_name}': {pass_count}/{len(results)} passed ({run.pass_rate:.1%})")
    return {"pass_rate": run.pass_rate, "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite-name", required=True)
    parser.add_argument("--write-results", action="store_true")
    args = parser.parse_args()

    asyncio.run(run_suite(args.suite_name, args.write_results))

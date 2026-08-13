# Evaluation & Testing

## Testing pyramid

See [`tests/README.md`](../../tests/README.md) for the full breakdown of
what each test tier needs. Summary: 27 unit/integration/agent tests run
fully offline (no Azure calls) and pass; API-layer tests validate the whole
DI container wires together with fake-but-valid config; e2e/load/security/
evaluation tests need a live deployed environment.

## LangGraph workflow tests

`agents/tests/` tests the deterministic routing logic (`route_after_router`,
`route_after_verification`) directly, and the LLM-calling nodes
(Compliance, Risk Assessment) against a scripted `FakeChatModel`
(`agents/tests/fakes.py`) rather than mocking Azure OpenAI at the SDK level
— this exercises the actual JSON-parsing and escalation logic (e.g. "a
failed compliance check forces risk_level to at least `high`, even if the
model said `low`") without needing network access or API costs in CI.

## RAG evaluation & LLM-as-judge

`tests/rag_evaluation/run_suite.py` runs a small labeled dataset
(`dataset.json`) through the real Azure AI Search index + Azure OpenAI
deployments, then uses a second LLM call as a judge to score groundedness
and relevance (0.0–1.0) and a pass/fail verdict. Results are written to the
`evaluation-results` Cosmos container via the same
`CosmosEvaluationRepository` the backend's `/evaluation/summary` endpoint
reads — so a CI run immediately shows up on the Evaluation Dashboard screen.

`tests/rag_evaluation/check_regression.py` gates the pipeline
(`.github/workflows/ci-cd.yml` stage 9): if the latest run's pass rate is
below `--min-pass-rate` (default 0.85 in CI), the pipeline fails before
reaching Production Approval.

## Human evaluation

The Reviewer Portal screen (`frontend/src/app/reviewer/page.tsx`) *is* the
human evaluation loop for production traffic — every Approve/Reject
decision is a human evaluation signal, recorded in the audit trail and
queryable via `GET /audit/{workflow_id}`. There is currently no separate
"human eval dashboard" beyond `docs/architecture/roadmap.md`'s tracked item.

## Load & security testing

- `tests/load/locustfile.py` — validates the Container Apps KEDA scale
  rules (HTTP concurrency for the backend, Service Bus queue depth for the
  agents worker) under load.
- `tests/security/zap-baseline.conf` — OWASP ZAP baseline scan; run against
  dev/test only, never prod.

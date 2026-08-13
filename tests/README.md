# Testing Strategy

Tests are split by what they need to run, not just by layer — this keeps
fast tests fast and makes it obvious what CI stage exercises what.

| Location | What | Needs |
|---|---|---|
| `backend/tests/unit/` | Domain logic (compliance gate, stage transitions) | Nothing — pure Python |
| `backend/tests/integration/` | Handler + domain orchestration, real logic against in-memory fakes (`fakes.py`) | Nothing — no Azure calls |
| `backend/tests/api/` | FastAPI app wiring, DI container construction, auth rejection | Fake-but-valid env vars; Azure SDK clients constructed but never called |
| `agents/tests/` | LangGraph node logic (routing, compliance/risk escalation) against a scripted `FakeChatModel` | Nothing — no real LLM calls |
| `tests/e2e/` | Post-deployment smoke tests | A live deployed environment (`SMOKE_TEST_API_BASE_URL`) |
| `tests/rag_evaluation/` | RAG groundedness + LLM-as-judge scoring, written to Cosmos DB for the Evaluation Dashboard | Live Azure AI Search + Azure OpenAI + Cosmos DB, Managed Identity/CLI credential |
| `tests/load/` | Locust load test validating Container Apps autoscaling | A live deployed environment |
| `tests/security/` | OWASP ZAP baseline scan config | A live deployed dev/test environment (never prod) |

All 27 of the unit/integration/agent tests were run and pass — see
`.github/workflows/ci-cd.yml` stage 2 for how CI runs them (and stage 8/9 for
the two that need a live environment).

Run everything that needs no live environment:

```bash
cd backend && pip install -e ".[dev]" && pytest tests/unit tests/integration tests/api
cd agents && pip install -e ".[dev]" && pytest tests
```

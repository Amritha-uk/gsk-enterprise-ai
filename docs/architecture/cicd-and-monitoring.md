# CI/CD & Monitoring

## Pipeline

`.github/workflows/ci-cd.yml` (primary) and
`deployment/azure-devops/azure-pipelines.yml` (equivalent, for teams
standardized on Azure DevOps) both implement the same 10 stages:

1. Lint (ruff, Bicep build, ESLint/tsc)
2. Unit Tests (backend + agents, `--cov-fail-under=70`)
3. Security Scan (Trivy, PSRule for Azure, pip-audit/npm audit)
4. Build Containers (backend + agents images → ACR)
5. Deploy Infrastructure (`az deployment sub create` against `main.bicep`; `what-if` only on PRs)
6. Deploy Backend (Container Apps image update, both backend + agents worker)
7. Deploy Frontend (Next.js build → Azure Static Web Apps)
8. Smoke Tests (`tests/e2e/smoke_test.py` against the live deployment)
9. AI Evaluation (`tests/rag_evaluation/`, gated on pass-rate regression)
10. Production Approval (GitHub Environment `production-approval` with
    required reviewers — only reachable from `main`)

Auth to Azure uses OIDC federated credentials (`azure/login@v2` with
`client-id`/`tenant-id`, no stored client secret) — a GitHub Environment
protection rule, not a stored password, gates production.

## Monitoring

Every Azure resource in `infrastructure/bicep/` has an `allLogs` +
`AllMetrics` diagnostic setting routed to the shared Log Analytics
workspace (`infrastructure/bicep/modules/monitoring.bicep`). Two alerts are
pre-wired:

- **`alert-backend-high-error-rate`** — metric alert on Application
  Insights failed request count.
- **`alert-agent-workflow-failure`** — log query alert on
  `AppTraces | where Message has "agent_workflow_failed"`, because a spike
  here means the regulatory pipeline itself is breaking, not just infra.

Both notify `ag-platform-oncall` (email — replace the placeholder address
before production use).

Application code emits structured JSON logs via `structlog`
(`backend/src/core/logging.py`, `agents/src/core/logging.py`) with a shared
`correlation_id` field, exported to Application Insights via
`azure-monitor-opentelemetry` — the same correlation ID APIM sets at the
edge threads through Service Bus messages into the agents worker's logs.

## Cost monitoring

Resource tags (`platform`, `environment`, `costCenter`, `dataClassification`)
are applied uniformly by `main.bicep` for Azure Cost Management chargeback
reporting per environment/cost center.

# GSK Enterprise AI Platform

Clinical Regulatory Intelligence Platform — a multi-agent, Azure-native
system that drafts regulatory content through an auditable LangGraph agent
pipeline and enforces a hard human-approval gate before anything publishes.
Built to GxP / 21 CFR Part 11 expectations.

**Start here:** [`docs/README.md`](docs/README.md) — full architecture,
data model, security, and chapter index.

## Repository layout

```
gsk-enterprise-ai/
  frontend/        Next.js + TypeScript + MUI + MSAL (Entra ID), 8 screens
  backend/         FastAPI, Clean Architecture + CQRS, Azure SDK integrations
  agents/          LangGraph multi-agent pipeline (Supervisor → ... → Reviewer Preparation)
  functions/       Azure Functions — multi-channel document intake (shared mailbox, SharePoint)
  workflows/       Event Grid / Service Bus / Logic Apps integration definitions
  infrastructure/  Bicep IaC — landing zone, all Azure resources
  prompts/         Versioned agent system prompts (loaded at runtime, not inlined in code)
  deployment/      GitHub Actions notes + Azure DevOps pipeline
  tests/           e2e smoke tests, RAG evaluation harness, load/security test configs
  docs/            Architecture, data model, security, compliance, runbooks
```

## Core pipeline

```
User → Supervisor → Planner → Conditional Router → Retrieval Agent →
Drafting Agent → Verification Agent → Compliance Agent → Risk Assessment
Agent → Reviewer Preparation → Human Approval → Publish
```

Human Approval + Publish are deliberately **not** LangGraph nodes — they're
backend API calls guarded by a domain-layer compliance gate
(`WorkflowExecution.publish()`) that cannot be bypassed by a prompt, a bug,
or a malformed graph resume. See
[`docs/architecture/agents-and-langgraph.md`](docs/architecture/agents-and-langgraph.md).

## Azure services in use

Azure AI Foundry (Azure OpenAI), Azure AI Search, Azure AI Document
Intelligence, Cosmos DB, PostgreSQL Flexible Server, Blob Storage, Redis,
Container Apps, Functions, API Management, Front Door + WAF, Static Web
Apps, Service Bus, Event Grid, Logic Apps, Container Registry, Key Vault,
Entra ID, Log Analytics + Application Insights, Microsoft Defender for
Cloud. Bicep only — no Terraform (see IaC rationale in
[`docs/architecture/enterprise-architecture.md`](docs/architecture/enterprise-architecture.md)).

## Getting started

### Prerequisites

- Azure CLI + Bicep CLI
- Python 3.12, Node.js 20
- An Azure subscription with the resource providers registered
  (`infrastructure/scripts/register-resource-providers.sh`)
- Entra ID App Registrations for the API and the frontend SPA — already
  created and filled into `infrastructure/bicep/environments/*.bicepparam`;
  App Roles still need to be defined and assigned (see
  [`docs/architecture/roadmap.md`](docs/architecture/roadmap.md))

### Deploy the landing zone

```bash
./infrastructure/scripts/deploy-landing-zone.sh dev --what-if   # review
./infrastructure/scripts/deploy-landing-zone.sh dev             # apply
```

### Run tests locally (no Azure required)

```bash
make test-offline
```

### Local development

```bash
make backend-dev     # FastAPI on :8000 (needs a .env — see backend/.env.example)
make agents-dev       # LangGraph worker (needs a .env — see agents/.env.example)
make frontend-dev    # Next.js on :3000 (needs a .env.local — see frontend/.env.example)
```

See the [`Makefile`](Makefile) for the full task list.

## CI/CD

`.github/workflows/ci-cd.yml` — 10 stages: Lint → Unit Tests → Security Scan
→ Build Containers → Deploy Infrastructure → Deploy Backend (+ Functions
ingestion app) → Deploy Frontend → Smoke Tests → AI Evaluation → Production
Approval. Azure DevOps equivalent: `deployment/azure-devops/azure-pipelines.yml`.

## Status

This is a full-breadth implementation: every layer above has real, tested,
working code — not stubs. 48 unit/integration/agent/ingestion tests pass
fully offline. Known gaps (Entra ID App Roles + assignment, canary
rollout, `.msg`-format email attachments) are tracked explicitly in
[`docs/architecture/roadmap.md`](docs/architecture/roadmap.md) rather than
left silent.

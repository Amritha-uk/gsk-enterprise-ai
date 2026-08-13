# Enterprise Architecture, Azure Landing Zone & Infrastructure

## System context

```
Browser (Next.js SPA) ──Entra ID OAuth2──▶ Azure Front Door + WAF ──▶ API Management
                                                                          │ validate-jwt (Entra ID)
                                                                          ▼
                                                          Container Apps: FastAPI backend
                                                                          │
                              ┌───────────────────────────────────────────┼──────────────────────┐
                              ▼                                          ▼                        ▼
                    Cosmos DB (workflow-executions,           Azure Service Bus            Azure AI Search /
                    document-metadata, audit-events,          (q-agent-workflow-           Azure OpenAI /
                    evaluation-results)                       triggered, ...)              Document Intelligence
                                                                          │
                                                                          ▼
                                                      Container Apps: LangGraph agents worker
                                                      (workflow-checkpoints container, Cosmos)
```

## Clean Architecture layering (backend & agents)

Both `backend/` and `agents/` follow the same dependency direction — inner
layers never import outer layers:

```
domain/          — entities, value objects, domain events, repository INTERFACES. Zero framework imports.
application/     — commands, queries, handlers, ports (interfaces) the domain needs from the outside world.
infrastructure/  — concrete Azure SDK implementations of those ports.
api/             — FastAPI routes, DI composition root (api/dependencies/container.py), middleware.
```

The composition root — [`backend/src/api/dependencies/container.py`](../../backend/src/api/dependencies/container.py)
— is the *only* place concrete Azure clients get constructed and wired to
application-layer ports. Nothing else in `domain/` or `application/` imports
`azure.*` directly; this is what lets `backend/tests/integration/` exercise
real handler logic against in-memory fakes with zero Azure calls.

## Why two databases (Cosmos DB + PostgreSQL)

| Store | Holds | Why |
|---|---|---|
| Cosmos DB | Document metadata, workflow executions, agent step audit records, immutable audit events, evaluation results | Schema-flexible, partition-scoped, high write throughput matches the event-driven agent pipeline |
| PostgreSQL Flexible Server | Users, review assignments | Relational joins (which reviewer, which workflow, due dates) are a better fit than document queries; Entra ID-only auth (`passwordAuth: 'Disabled'` in [`postgresql.bicep`](../../infrastructure/bicep/modules/postgresql.bicep)) |

See [`data-model/data-model.md`](../data-model/data-model.md) for the full schema.

## Azure Landing Zone (resource groups)

`infrastructure/bicep/main.bicep` deploys 9 resource groups per environment
under subscription `60640afb-b98e-4a20-a585-c43527289a71` (management group
`f925cb5d-7c65-4b54-a7b0-b29866a47797`), region **UK South**:

| Resource Group | Contains |
|---|---|
| `rg-*-network` | VNet, subnets, NSGs, private DNS zones |
| `rg-*-monitoring` | Log Analytics, Application Insights, alerts |
| `rg-*-security` | Key Vault, user-assigned managed identities |
| `rg-*-data` | Cosmos DB, PostgreSQL, Storage, Redis |
| `rg-*-ai` | Azure AI Foundry (Azure OpenAI), AI Search, Document Intelligence |
| `rg-*-integration` | Service Bus, Event Grid, Container Registry, Logic Apps |
| `rg-*-gateway` | API Management |
| `rg-*-compute` | Container Apps Environment (backend API + agents worker), Functions |
| `rg-*-frontend` | Front Door + WAF, Static Web App |

Governance guardrails (allowed regions, deny-public-network-access,
require-managed-identity) are assigned once at the **management group**
scope by [`infrastructure/bicep/policies/management-group-policies.bicep`](../../infrastructure/bicep/policies/management-group-policies.bicep)
— every subscription under that management group inherits them.

## Zero Trust network posture

Every PaaS service has `publicNetworkAccess: 'Disabled'` and a Private
Endpoint into `snet-private-endpoints`; the only public ingress into the
whole platform is Azure Front Door → APIM (internal VNet mode) → Container
Apps (internal ingress only). See
[`infrastructure/bicep/modules/network.bicep`](../../infrastructure/bicep/modules/network.bicep)
for the full private DNS zone list.

## Deployment topology per workload

| Workload | Hosting | Why |
|---|---|---|
| Backend API | Container Apps (internal ingress, KEDA HTTP scaling) | Stateless, needs autoscale on request concurrency |
| Agents worker | Container Apps (**no ingress** — Service Bus queue consumer) | Background processing; KEDA scales on `q-agent-workflow-triggered` queue depth, not HTTP |
| Frontend | Azure Static Web Apps (Next.js hybrid) behind Front Door | Spec-mandated; SWA runs its own Next.js build/adapter detection |
| Ingestion glue | Azure Functions (Flex Consumption, VNet-integrated) | Event-driven blob/Event Grid triggers |

See [`infrastructure/bicep/modules/container-apps.bicep`](../../infrastructure/bicep/modules/container-apps.bicep)
for why the agents worker deliberately has no ingress or HTTP probes.

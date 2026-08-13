# Data Model

## Cosmos DB (NoSQL API) — `gsk-eaip` database

Provisioned by [`infrastructure/bicep/modules/cosmos-db.bicep`](../../infrastructure/bicep/modules/cosmos-db.bicep).
Partition key paths are **snake_case** to match the JSON produced by
Python's `dataclasses.asdict()` in the repositories that write them — a
camelCase path would silently never match any document (a real bug caught
and fixed during development of this platform).

| Container | Partition key | Owner | Entity | Repository |
|---|---|---|---|---|
| `document-metadata` | `/document_id` | backend | `Document` | `CosmosDocumentRepository` |
| `workflow-executions` | `/workflow_id` | backend | `WorkflowExecution` | `CosmosWorkflowRepository` |
| `agent-executions` | `/workflow_id` | agents (writer), backend (reader) | `AgentStep` | `CosmosWorkflowRepository` |
| `workflow-checkpoints` | `/thread_id` | agents | LangGraph internal checkpoint state | `CosmosCheckpointSaver` |
| `audit-events` | `/entity_id` | backend | `AuditEvent` (append-only, 7-year TTL) | `CosmosAuditRepository` |
| `evaluation-results` | `/run_id` | CI pipeline (`tests/rag_evaluation/`) | `EvaluationRun` | `CosmosEvaluationRepository` |

`audit-events` has `ttl: 220752000` seconds (7 years) at the container level
for GxP retention; every other container is `ttl: -1` (no expiry — Cosmos
TTL is opt-in per item).

## PostgreSQL Flexible Server — `gsk_eaip` database

Entra ID-only auth (`passwordAuth: 'Disabled'`,
[`postgresql.bicep`](../../infrastructure/bicep/modules/postgresql.bicep)).
Schema managed by Alembic ([`backend/alembic/`](../../backend/alembic/)),
not `Base.metadata.create_all`.

| Table | Purpose |
|---|---|
| `users` | Entra ID object ID, display name, email, department |
| `review_assignments` | Which reviewer a workflow is routed to, decision, due date — see `ReviewAssignmentRepository` |

Why relational for this and not Cosmos: reviewer assignments are queried
and joined against user/role data far more often than read as standalone
documents (see `docs/architecture/enterprise-architecture.md` for the full
two-database rationale).

## Domain entity reference

Framework-free dataclasses in [`backend/src/domain/entities/`](../../backend/src/domain/entities/):

- `Document` — a source artifact; `DocumentStatus` lifecycle: `uploaded → processing → in_workflow → awaiting_review → approved/rejected → published` (or `quarantined`). `source_channel` (`SourceChannel` enum: `manual_upload` | `email` | `sharepoint`) + `source_reference` trace every document back to how it entered the platform — see `docs/architecture/ingestion.md`.
- `WorkflowExecution` — the aggregate root enforcing the human-approval compliance gate; `WorkflowStage` pipeline order lives in `domain/value_objects/workflow_stage.py::PIPELINE_ORDER`.
- `AgentStep` — one node execution; feeds the Agent Execution Timeline screen.
- `AuditEvent` — immutable; `AuditAction` enum of every recordable action.
- `ReviewAssignment` — Postgres-backed; `ReviewDecision` enum.
- `EvaluationRun` — one scored run of the RAG/LLM-as-judge suite.

## Blob Storage containers

`infrastructure/bicep/modules/storage.bicep`: `source-documents`,
`draft-outputs`, `verified-outputs`, `evidence-packs`,
`ai-search-datasource`, `quarantine`, `ingestion-state` (Graph delta-query
checkpoints — see `docs/architecture/ingestion.md`). Versioning + 30-day
soft delete enabled at the storage-account level.

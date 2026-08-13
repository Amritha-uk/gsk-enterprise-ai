# LangGraph & Agent Specifications

## Why LangGraph

The platform's core value is a deterministic, auditable, resumable
multi-step pipeline with a mandatory human-in-the-loop gate. LangGraph gives
us: (1) a typed state schema shared across nodes
([`agents/src/state/workflow_state.py`](../../agents/src/state/workflow_state.py)),
(2) conditional edges for the Router and bounded-retry logic, and (3) a
checkpointer abstraction we back with Cosmos DB
([`agents/src/graph/cosmos_checkpointer.py`](../../agents/src/graph/cosmos_checkpointer.py))
so a crashed worker resumes a thread instead of reprocessing from scratch.

## The pipeline

```
User → Supervisor → Planner → Conditional Router → Retrieval Agent →
Drafting Agent → Verification Agent → Compliance Agent → Risk Assessment
Agent → Reviewer Preparation → [Human Approval → Publish happen in the
                                 backend API, NOT in this graph]
```

Graph definition: [`agents/src/graph/workflow_graph.py`](../../agents/src/graph/workflow_graph.py).

## Agent specifications

| Agent | Node file | Model | Responsibility |
|---|---|---|---|
| Supervisor | `nodes/supervisor.py` | none (pure logic) | Validates the incoming state before committing compute |
| Planner | `nodes/planner.py` | `gpt-4o-mini` | Decomposes the source document into a retrieval + drafting plan |
| Conditional Router | `nodes/router.py` | none (pure logic) | Decides whether RAG retrieval is needed before drafting |
| Retrieval Agent | `nodes/retrieval_agent.py` | embeddings only | Hybrid (vector + keyword + semantic) search over Azure AI Search |
| Drafting Agent | `nodes/drafting_agent.py` | `gpt-4o` | Produces the regulatory draft; every claim must cite `[source: id]` or flag `[NEEDS HUMAN INPUT]` |
| Verification Agent | `nodes/verification_agent.py` | `gpt-4o-mini` | LLM-as-judge pass checking for unsupported claims; bounded retry (max 2 attempts) back to Drafting on failure |
| Compliance Agent | `nodes/compliance_agent.py` | `gpt-4o` | Evaluates the draft against each configured GxP rule independently, records every finding |
| Risk Assessment Agent | `nodes/risk_assessment_agent.py` | `gpt-4o` | Assigns risk_level; **hard-coded floor**: a failed compliance check always forces at least `high` risk regardless of model output |
| Reviewer Preparation | `nodes/reviewer_preparation.py` | `gpt-4o-mini` | Produces the human-readable reviewer briefing; last automated node |

## Why Human Approval + Publish are NOT graph nodes

Human-in-the-loop is not "pause the graph and wait" — it's a deliberate
architectural boundary. The graph's job ends at Reviewer Preparation; the
backend API owns everything after that:

- `POST /api/v1/workflows/{id}/approve` → `RecordHumanApprovalHandler`
- `POST /api/v1/workflows/{id}/publish` → `PublishDocumentHandler`, which
  calls `WorkflowExecution.publish()` — the method that raises
  `ComplianceGateError` (HTTP 409) if the required approval count isn't met.

This means the compliance gate is enforced by a domain method with unit
test coverage ([`backend/tests/unit/test_workflow_execution.py`](../../backend/tests/unit/test_workflow_execution.py)),
not by graph control flow — it cannot be bypassed by an agent bug, a
prompt injection, or a malformed graph resume.

## Worker process

[`agents/src/worker.py`](../../agents/src/worker.py) consumes
`q-agent-workflow-triggered`, runs the compiled graph via `astream(...,
stream_mode="updates")`, and after **every** node completion writes an
`AgentStep` audit record and advances the `WorkflowExecution.current_stage`
in Cosmos DB — the same documents the backend's
`CosmosWorkflowRepository` reads, making the two independently-deployed
services interoperate through a shared data contract rather than shared code.

## Two Cosmos containers, two owners — do not confuse them

| Container | Owner | Partition key | Purpose |
|---|---|---|---|
| `workflow-executions` | backend | `/workflow_id` | The business `WorkflowExecution` aggregate |
| `workflow-checkpoints` | agents | `/thread_id` | LangGraph's own internal checkpointer state |

These were originally the same container in an earlier draft of this
platform and caused a partition-key mismatch bug — kept separate deliberately
now. See [`infrastructure/bicep/modules/cosmos-db.bicep`](../../infrastructure/bicep/modules/cosmos-db.bicep).

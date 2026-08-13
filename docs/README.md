# GSK Enterprise AI Platform — Documentation Index

Clinical Regulatory Intelligence Platform: a multi-agent, Azure-native system
that ingests regulatory/clinical source documents, drafts regulatory content
through an auditable LangGraph agent pipeline, and enforces a hard
human-approval gate before anything publishes — built to GxP / 21 CFR Part 11
expectations.

## 1. Executive Summary

GSK regulatory affairs teams spend a large share of reviewer time on
mechanical drafting and evidence-gathering work rather than judgment calls.
This platform automates the draft-and-verify loop (Supervisor → Planner →
Retrieval → Drafting → Verification → Compliance → Risk Assessment →
Reviewer Preparation) while keeping every publish decision behind a human
approval gate that cannot be bypassed in code — see
[`backend/src/domain/entities/workflow_execution.py`](../backend/src/domain/entities/workflow_execution.py)
`WorkflowExecution.publish()`. Every state-changing action is written to an
append-only Cosmos DB audit trail with a 7-year retention TTL.

## 2. Business Requirements

- Ingest source regulatory/clinical documents from manual upload, a shared
  mailbox, or SharePoint (PDF, DOCX, scanned images, `.eml`, zipped
  batches) and extract structured text (Azure AI Document Intelligence) —
  see [`architecture/ingestion.md`](architecture/ingestion.md).
- Draft regulatory content grounded in retrieved evidence, never fabricated —
  the Drafting Agent's system prompt requires inline `[source: id]` citations
  or an explicit `[NEEDS HUMAN INPUT]` marker (see
  [`agents/src/nodes/drafting_agent.py`](../agents/src/nodes/drafting_agent.py)).
- Route high/critical-risk output through **dual** human approval before
  publish (see `WorkflowExecution.required_approval_count()`).
- Full audit trail: who did what, when, on every workflow (immutable, 7-year
  retention — [`backend/src/domain/entities/audit_event.py`](../backend/src/domain/entities/audit_event.py)).
- No data plane leaves Azure; no public endpoints on any data service
  (Private Endpoints + VNet everywhere — see
  [`infrastructure/bicep/modules/network.bicep`](../infrastructure/bicep/modules/network.bicep)).

## Chapter Index

| # | Chapter | Location |
|---|---|---|
| 1–2 | Executive Summary, Business Requirements | this file |
| 3–5 | Enterprise Architecture, Azure Landing Zone, Infrastructure | [`architecture/enterprise-architecture.md`](architecture/enterprise-architecture.md) |
| — | Multi-channel document ingestion (email, SharePoint, manual upload) | [`architecture/ingestion.md`](architecture/ingestion.md) |
| 6–7 | LangGraph, Agent Specifications | [`architecture/agents-and-langgraph.md`](architecture/agents-and-langgraph.md) |
| 8 | API Design | [`architecture/api-design.md`](architecture/api-design.md) |
| 9 | Data Model | [`data-model/data-model.md`](data-model/data-model.md) |
| 10 | Security | [`security/security.md`](security/security.md) |
| 11–12 | Evaluation, Testing | [`architecture/evaluation-and-testing.md`](architecture/evaluation-and-testing.md) |
| 13–14 | CI/CD, Monitoring | [`architecture/cicd-and-monitoring.md`](architecture/cicd-and-monitoring.md) |
| 15 | Production Deployment | [`runbooks/production-deployment.md`](runbooks/production-deployment.md) |
| 16 | Roadmap | [`architecture/roadmap.md`](architecture/roadmap.md) |
| — | GxP / 21 CFR Part 11 compliance mapping | [`compliance/gxp-21-cfr-part-11.md`](compliance/gxp-21-cfr-part-11.md) |
| — | Event-driven integration (Service Bus, Event Grid, Logic Apps) | [`../workflows/README.md`](../workflows/README.md) |

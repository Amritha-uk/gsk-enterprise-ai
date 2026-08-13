# GxP / 21 CFR Part 11 Control Mapping

This platform is **validation-ready**, not pre-validated — the controls
below are the technical foundation a formal computer system validation
(CSV/CSA) effort would build on, not a substitute for one.

| 21 CFR Part 11 requirement | Platform control | Implementation |
|---|---|---|
| §11.10(a) Validation of systems to ensure accuracy, reliability | Automated test suite gates every deploy | `.github/workflows/ci-cd.yml` stages 2, 8, 9 |
| §11.10(b) Ability to generate accurate, complete copies of records | Audit trail export via API | `GET /api/v1/audit/{entity_id}` |
| §11.10(e) Secure, computer-generated, time-stamped audit trail | Append-only `AuditEvent`, 7-year Cosmos TTL | `domain/entities/audit_event.py`, `CosmosAuditRepository.append()` uses `create_item` (never `upsert_item`) |
| §11.10(d) Limiting system access to authorized individuals | Entra ID auth + App Roles, RBAC on every Azure resource | `docs/security/security.md` RBAC table |
| §11.10(k) Change control over documentation | Infrastructure as Code, PR-gated | Bicep + GitHub PR review + `what-if` on every PR |
| §11.50 / §11.70 Signature manifestations linked to records | Human approval recorded with reviewer's Entra ID object ID, immutable | `WorkflowExecution.record_human_approval()`, `AuditAction.HUMAN_APPROVAL_GRANTED` |
| §11.10(g) Authority checks (who can perform an operation) | `require_role()` dependency per route | `api/dependencies/auth.py` |
| §11.30 Controls for open systems (encryption, authentication) | TLS 1.2+ everywhere, Private Endpoints, Entra ID-only auth | `infrastructure/bicep/modules/*` (`minimumTlsVersion`, `disableLocalAuth`) |

## The platform's core compliance guarantee

`WorkflowExecution.publish()` (`backend/src/domain/entities/workflow_execution.py`)
raises `ComplianceGateError` unless `len(human_approvals) >=
required_approval_count()`. High/critical risk requires **two** independent
approvals. This is enforced in the domain layer with dedicated unit test
coverage (`backend/tests/unit/test_workflow_execution.py`) — not a UI
convention that a direct API call could bypass.

## Retention

- Audit events: 7 years (`ttl: 220752000` seconds on the `audit-events`
  Cosmos container).
- Application logs: 365 days in production
  (`infrastructure/bicep/modules/monitoring.bicep` `retentionInDays`).
- Document blobs: versioned, 30-day soft-delete (not a substitute for the
  audit trail, which is the authoritative record).

## What this platform does NOT claim

- It does not claim FDA/EMA pre-approval of the AI-generated content itself
  — every publish still requires human regulatory affairs judgment.
- It does not claim formal IQ/OQ/PQ validation has been performed — that is
  an organizational process this technical foundation supports, not
  something code can assert about itself.

# API Design

FastAPI backend, versioned under `/api/v1`. Full route definitions:
[`backend/src/api/v1/routes/`](../../backend/src/api/v1/routes/).

## Resources

| Resource | Routes | Auth |
|---|---|---|
| Documents | `POST /documents`, `GET /documents/{id}` | Any authenticated user |
| Workflows | `POST /workflows/{document_id}/start`, `GET /workflows/{id}`, `GET /workflows/pending-review`, `POST /workflows/{id}/approve`, `POST /workflows/{id}/reject`, `POST /workflows/{id}/publish` | `approve`/`reject`/`pending-review` require `Reviewer` role; `publish` requires `Approver` role |
| Reviews | `GET /reviews/mine` | `Reviewer` role |
| Chat | `POST /chat/ask` | Any authenticated user |
| Audit | `GET /audit/{entity_id}` | `Auditor` role |
| Evaluation | `GET /evaluation/summary` | `Admin` role |
| Admin | `GET /admin/config` | `Admin` role |
| Health | `GET /health/live`, `GET /health/ready` | None (Container Apps probes) |

Roles (`Reviewer`, `Approver`, `Auditor`, `Admin`) are Entra ID App Roles,
enforced by `api/dependencies/auth.py::require_role`, checked against the
`roles` claim of the validated JWT — not a database table. There is
deliberately no user/role CRUD API in this platform; see
[`api/v1/routes/admin.py`](../../backend/src/api/v1/routes/admin.py) for why
(Entra ID is the single source of truth for identity).

## CQRS pattern

Every route depends only on `application.mediator.Mediator`
(`api/dependencies/mediator.py`) — never on a concrete handler. Commands
mutate state (`application/commands/`), queries read it
(`application/queries/`), and each has exactly one registered handler (wired
in `api/dependencies/container.py::build_container`). This keeps routes thin
and makes the command/query pipeline the single place to add cross-cutting
concerns later (validation, retry) without touching every route.

## Auth: defense in depth

Two independent JWT validations occur on every authenticated request:

1. **APIM** (`infrastructure/bicep/modules/apim.bicep` `validate-jwt` policy)
   — the network-edge gate.
2. **Backend** (`infrastructure/auth/entra_id_jwt_validator.py`) — re-validates
   regardless of network path, per the platform's Zero Trust principle
   ("never trust network position alone").

## Correlation IDs

`api/middleware/correlation_id_middleware.py` binds `X-Correlation-Id`
(set by APIM at the edge, or generated if absent) to a `contextvars`-scoped
logging context. Every handler stamps the same correlation ID onto its
audit event and any published domain event — one ID traces a request from
browser click through Service Bus through the agents worker to the Cosmos
audit record.

## Error mapping

`api/middleware/error_handler.py` maps domain exceptions
(`core/exceptions.py`) to HTTP status codes:

| Exception | HTTP status |
|---|---|
| `EntityNotFoundError` | 404 |
| `ValidationFailedError` | 422 |
| `WorkflowStateError` | 409 |
| `ComplianceGateError` | 409 (publish blocked — see `WorkflowExecution.publish()`) |
| `UnauthorizedActionError` | 403 |

# Security

## Identity

- **Users**: Microsoft Entra ID only. No local accounts, no password auth
  anywhere in the platform (Postgres `passwordAuth: 'Disabled'`, Cosmos
  `disableLocalAuth: true`, Storage `allowSharedKeyAccess: false`, Redis
  `disableAccessKeyAuthentication: true`, Search/OpenAI/Doc Intelligence all
  `disableLocalAuth: true`).
- **Workloads**: one user-assigned managed identity per workload — backend,
  agents worker, Functions (`infrastructure/bicep/modules/identity.bicep`).
  No shared identities: least-privilege, independently rotatable,
  independently auditable in Entra ID sign-in logs.

## RBAC — who can access what

Every cross-service permission in this platform is an explicit Azure RBAC
role assignment in `infrastructure/bicep/main.bicep`, not a broad
`Contributor` grant:

| Identity | Resource | Role | Why |
|---|---|---|---|
| backend, agents, functions UAMIs | Key Vault | Key Vault Secrets User | Read secrets only, never manage them |
| backend, agents, functions UAMIs | Storage | Storage Blob Data Contributor | Read/write source & draft documents |
| AI Search (system identity) | Storage | Storage Blob Data Reader | Indexer pulls documents, cannot write |
| backend, agents, functions UAMIs | Cosmos DB | Cosmos DB Built-in Data Contributor (data-plane RBAC) | Read/write workflow & audit data |
| backend, agents UAMIs | Azure OpenAI | Cognitive Services OpenAI User | Model inference only |
| agents, functions UAMIs | Document Intelligence | Cognitive Services User | OCR only |
| backend, agents UAMIs | AI Search | Search Index Data Contributor | Index/query, not service management |
| backend, agents, functions UAMIs | Service Bus | Azure Service Bus Data Owner | Send/receive on the platform's own queues |
| backend, agents UAMIs | Container Registry | AcrPull | Pull images only, cannot push |

App-level authorization (Entra ID App Roles — `Reviewer`, `Approver`,
`Auditor`, `Admin`) is enforced in `api/dependencies/auth.py::require_role`
and is a separate concern from the infrastructure RBAC table above.

**One deliberate exception**: the Functions UAMI also holds Microsoft Graph
*application permissions* (`Mail.Read`, `Sites.Selected`), granted directly
to its own service principal rather than via Azure RBAC — Graph's
authorization model isn't something Bicep/ARM manages, so this one grant is
a separate, explicitly human-run script requiring Application
Administrator, not something the platform's deployment identity can do
itself. See `infrastructure/scripts/grant-graph-permissions-to-functions-identity.ps1`
and `docs/architecture/ingestion.md`.

## Network — Zero Trust

- Every PaaS service: `publicNetworkAccess: 'Disabled'` + Private Endpoint
  into `snet-private-endpoints`.
- NSG on that subnet: deny-all inbound from Internet.
- The **only** public ingress: Front Door + WAF (Premium, Prevention mode,
  Microsoft Default + Bot Manager rule sets) → APIM (internal VNet mode) →
  Container Apps (internal ingress only — see
  `infrastructure/bicep/modules/container-apps.bicep`).
- Defense in depth on auth: APIM validates the Entra ID JWT at the edge
  (`apim.bicep` `validate-jwt` policy); the backend re-validates
  independently (`infrastructure/auth/entra_id_jwt_validator.py`) rather than
  trusting network position.

## Secrets

Key Vault (Premium SKU, RBAC-authorized, purge protection, private endpoint
only) is the only place secrets live. Application code never reads a
connection string or API key from an environment variable — only resource
*endpoints* (see `backend/.env.example` / `agents/.env.example` comments).
Container Apps secrets (e.g. the Logic App reviewer-notification webhook
URL) use Container Apps' native encrypted secret store, referenced via
`secretRef`, never a plain env var.

## GxP / 21 CFR Part 11

See [`../compliance/gxp-21-cfr-part-11.md`](../compliance/gxp-21-cfr-part-11.md)
for the full control mapping. The two load-bearing guarantees:

1. **No publish without human approval** — enforced by
   `WorkflowExecution.publish()` raising `ComplianceGateError`, not by UI
   convention. High/critical risk requires **two** independent approvals.
2. **Immutable, 7-year audit trail** — `AuditRepository.append()` uses
   Cosmos `create_item` (not `upsert_item`): an attempt to reuse an event ID
   fails loudly rather than silently overwriting an existing record.

## Threat monitoring

Azure Defender for Cloud + Microsoft Sentinel (see Part 2 spec) watch the
subscription; Key Vault, Storage, and Cosmos all have `allLogs` diagnostic
settings routed to the shared Log Analytics workspace
(`infrastructure/bicep/modules/monitoring.bicep`), with resource-log
retention set to 365 days in prod.

## CI/CD security gates

`.github/workflows/ci-cd.yml` stage 3 runs Trivy (filesystem CVE + secret
scan, fails on CRITICAL/HIGH), PSRule for Azure (Bicep security posture),
and `pip-audit`/`npm audit`. See
[`tests/security/zap-baseline.conf`](../../tests/security/zap-baseline.conf)
for the OWASP ZAP baseline scan run against deployed dev/test environments.

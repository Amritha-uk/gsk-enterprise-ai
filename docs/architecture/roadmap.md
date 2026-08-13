# Roadmap

This platform was built as a full-breadth scaffold in one implementation
pass (IaC → backend → agents → frontend → integration → CI/CD → tests →
docs), prioritizing "every layer has a real, working vertical slice" over
"one layer is 100% feature-complete." The following are known, deliberate
gaps — not oversights — tracked here for the next iteration.

## Near-term

- **Entra ID App Roles + role assignment**: the tenant, `gsk-eaip-db-admins`
  group, and both App Registrations (`gsk-eaip-backend-api`,
  `frontend-spa`) now exist and are filled into
  `infrastructure/bicep/environments/*.bicepparam`. Still outstanding: define
  the `Reviewer` / `Approver` / `Auditor` / `Admin` App Roles on
  `gsk-eaip-backend-api` (App registrations → App roles → Create app role),
  assign them to the right users/groups (Enterprise applications →
  `gsk-eaip-backend-api` → Users and groups), expose the `access_as_user`
  API scope, and grant the frontend SPA registration permission to request
  it (API permissions → Add a permission → APIs my organization uses →
  `gsk-eaip-backend-api`) — without these, every `require_role(...)`-gated
  endpoint in `api/dependencies/auth.py` will 403 for everyone.
- **Canary/weighted rollout**: Container Apps `activeRevisionsMode:
  'Multiple'` is set up for it, but the CI pipeline currently does a direct
  single-revision cutover. Add a traffic-weight shifting step for prod.
- **Graph permission grant for multi-channel ingestion**: `functions/`
  (email + SharePoint intake, see `docs/architecture/ingestion.md`) is
  fully built and tested, but both pollers no-op until
  `infrastructure/scripts/grant-graph-permissions-to-functions-identity.ps1`
  is run by someone holding Application Administrator / Global
  Administrator, and `graphMailboxAddress` /  `graphSharepointSiteId` /
  `graphSharepointDriveId` are set in the environment's `.bicepparam`.
- **Auto-start workflow on ingestion**: email/SharePoint documents land in
  `document-metadata` with `status: "uploaded"` same as a manual upload, but
  nothing calls `POST /workflows/{document_id}/start` for them automatically
  — a reviewer (or a scheduled job) still has to trigger the workflow
  manually today, same as with a manual upload.
- **Outlook `.msg` attachments**: `functions/ingestion/file_type_router.py`
  parses `.eml` (RFC 822) but not the native OLE2 `.msg` format — only
  matters for a `.msg` file arriving as an email attachment or via
  SharePoint (the mailbox poller itself gets attachments split out by Graph
  already, so this doesn't affect direct mailbox ingestion).
- **`q-publish-approved` consumer**: produced by `PublishDocumentHandler`
  as a durable handoff point for a future downstream regulatory submission
  gateway; no such gateway exists yet.

## Medium-term

- **Shared TypeScript/OpenAPI codegen**: `frontend/src/types/api.ts` is
  manually kept in sync with the backend's Pydantic response models. Adding
  an OpenAPI-to-TypeScript codegen step to CI would remove this drift risk.
- **Dedicated human-evaluation dashboard**: currently the Reviewer Portal's
  approve/reject actions are the human evaluation signal, but there's no
  aggregated view of reviewer agreement rate, turnaround time, or
  inter-reviewer consistency.
- **Multi-tenant / multi-brand support**: the platform currently assumes a
  single GSK regulatory affairs tenant; the naming convention
  (`infrastructure/bicep/modules/naming.bicep`) and Cosmos partitioning
  would need a tenant discriminator to safely support more than one.

## Long-term

- **Fine-tuned/domain-adapted models**: currently uses stock `gpt-4o` /
  `gpt-4o-mini` deployments; evaluate fine-tuning on GSK's own approved
  regulatory corpus once enough evaluation history exists in
  `evaluation-results` to measure the uplift.
- **Cross-region DR runbook**: Cosmos multi-region write and Postgres HA are
  wired for `prod`, but there's no tested failover runbook yet — see
  `docs/runbooks/production-deployment.md`.

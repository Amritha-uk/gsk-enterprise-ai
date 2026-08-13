# Multi-Channel Document Ingestion

Three intake channels feed the same pipeline, converging on the same
`Document` entity and `document-metadata` Cosmos container — nothing
downstream (workflow start, Retrieval Agent, audit trail) needs to know
which channel a document arrived through.

| Channel | Entry point | Trigger |
|---|---|---|
| Manual upload | `backend` `POST /documents` | User action in the Document Upload screen |
| Shared mailbox | `functions/ingestion/mailbox_poller.py` | Timer, every 5 minutes |
| SharePoint / OneDrive | `functions/ingestion/sharepoint_poller.py` | Timer, every 15 minutes |

## Why a separate `functions/` app, not more code in `backend/`

Email and SharePoint polling are background, unattended, timer-driven work
with no HTTP request behind them — exactly what Azure Functions is for. The
backend Container App stays a pure request/response API; the agents
Container App stays a pure Service Bus consumer. Functions is the third,
genuinely different compute shape (event/timer-triggered, scale-to-zero),
so it gets its own deployable rather than being bolted onto either existing
service.

## Wire contract, not shared code

`functions/ingestion/document_ingestion.py`'s `IngestionPipeline` writes the
**exact same JSON shape** to `document-metadata` and `audit-events` that
`backend/src/infrastructure/persistence/cosmos_document_repository.py`
reads — see that file's module docstring for the explicit warning that
changing one without the other is a breaking change. This is the same
pattern already used between `backend` and `agents` (see
`docs/architecture/agents-and-langgraph.md`).

## File-type routing

`functions/ingestion/file_type_router.py` classifies every inbound file by
extension/content-type/magic, independent of what the source channel
claims the type is (email attachments and SharePoint items routinely carry
wrong or missing MIME types):

- **PDF, Office formats (DOCX/XLSX/PPTX), images** → Azure AI Document
  Intelligence (`prebuilt-layout`)
- **`.txt`, `.csv`, `.md`** → used as plain text directly, no OCR needed
- **`.eml`** (RFC 822 email) → parsed into body text + attachments, each
  recursively re-classified and ingested as its own document
- **`.zip`** → expanded one level (not recursively — a zip inside a zip is
  sent to Document Intelligence as-is and will quarantine if it can't
  extract meaningful text)
- **Unrecognized extension** → still routed to Document Intelligence rather
  than dropped. The router fails *open* to an extraction attempt, never
  silently discards a file — anything that genuinely can't be processed
  ends up `quarantined` (a real `Document` record with `status:
  "quarantined"`, visible in the audit trail), never silently missing.

Outlook's native `.msg` binary format is **not** parsed by
`parse_eml()` — Microsoft Graph's mailbox API already returns messages as
structured JSON with attachments split out, so `.msg` parsing only matters
for a `.msg` file arriving as an attachment or via SharePoint, which is
untested territory (tracked in `docs/architecture/roadmap.md`).

## Authentication: Graph permissions on a Managed Identity, not a secret

The Functions app's user-assigned managed identity gets Microsoft Graph
**application permissions** (`Mail.Read`, `Sites.Selected`) granted directly
to its own service principal — see
`infrastructure/scripts/grant-graph-permissions-to-functions-identity.ps1`.
This is the platform's one necessary exception to pure Bicep/RBAC
automation: Graph application-permission grants live in Entra ID's
authorization model, which ARM/Bicep does not manage, and granting them
requires a directory role (Application Administrator or Global
Administrator) that a deployment identity should not hold. It is a
one-time, explicitly human-run script — not something CI/CD executes.

`Sites.Selected` was chosen over the broader `Sites.Read.All` deliberately:
it grants the Functions identity *zero* access to any SharePoint site until
that same script also grants site-level read access to one specific site
(`POST /sites/{id}/permissions`) — least privilege, consistent with every
other RBAC grant in this platform (see `docs/security/security.md`).

## Both pollers are disabled by default

`graphMailboxAddress`, `graphSharepointSiteId`, and `graphSharepointDriveId`
default to empty strings in every `.bicepparam` file
(`infrastructure/bicep/environments/*.bicepparam`) — each poller's Azure
Function checks its own configuration at the top of its timer handler
(`function_app.py`) and no-ops if unconfigured, rather than the platform
assuming these channels exist. Enable a channel by: (1) running the Graph
permission grant script, (2) setting the corresponding `.bicepparam`
values, (3) redeploying.

## Delta-query checkpointing

Both pollers use Microsoft Graph delta queries (`/messages/delta`,
`/root/delta`) so each run only processes what changed since the last one.
The `@odata.deltaLink` checkpoint is persisted as a small JSON blob per
poller in the `ingestion-state` Blob container
(`functions/ingestion/state_store.py`) — deliberately not Cosmos, since this
is poller bookkeeping, not platform domain data.

## Traceability

Every `Document` created through email or SharePoint carries
`source_channel` (`email` | `sharepoint` | `manual_upload`) and
`source_reference` (the originating Graph message ID or drive item ID) —
see `backend/src/domain/entities/document.py::SourceChannel`. A
system-actor `AuditEvent` (`actor_type: "system"`, `actor_id:
"system:<channel>-ingestion"`) is recorded for every ingested document, same
as a human upload, so the audit trail never has an unexplained document.

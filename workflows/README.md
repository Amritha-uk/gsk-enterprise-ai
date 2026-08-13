# Event-Driven Integration

This directory holds the platform's event/workflow *definitions* — the IaC
that deploys them lives in `infrastructure/bicep/modules/{service-bus,event-grid,logic-apps}.bicep`.

## Two integration mechanisms, deliberately different jobs

| Mechanism | Used for | Guarantee |
|---|---|---|
| Service Bus queues | Point-to-point handoff between exactly one producer and one consumer microservice | At-least-once delivery, DLQ, ordered |
| Event Grid custom topic | Fan-out notification to N heterogeneous subscribers (Logic Apps, future webhooks) | Best-effort push with retry, not guaranteed-once |

Every queue below has a real producer and consumer in application code —
none are provisioned speculatively:

| Queue | Producer | Consumer |
|---|---|---|
| `q-document-ingested` | `backend` `UploadDocumentHandler` | *(extension point — future OCR/ingestion Function)* |
| `q-agent-workflow-triggered` | `backend` `StartWorkflowHandler` | `agents` `worker.py` |
| `q-human-review-required` | `agents` `worker.py` | Reviewer Portal polls workflow status; queue is the durable record |
| `q-publish-approved` | `backend` `PublishDocumentHandler` | *(extension point — future regulatory submission gateway)* |

## Event Grid catalog

See `event-grid/schemas/*.json` for the JSON Schema of each CloudEvent.
Published from `backend/src/application/handlers/workflow_handlers.py` via
`infrastructure/messaging/event_grid_publisher.py`:

- `GSK.EAIP.HumanApprovalGranted`
- `GSK.EAIP.WorkflowRejected` → routed to `logic-apps/compliance-escalation-workflow.json`
- `GSK.EAIP.DocumentPublished`

## Logic Apps

- **`reviewer-notification-workflow.json`** — HTTP-triggered directly by
  `agents/src/worker.py` (`REVIEWER_NOTIFICATION_WEBHOOK_URL`) once a workflow
  reaches Reviewer Preparation. Notifies reviewers in Teams, then waits
  `escalationTimeoutHours` (default 24, the GxP timeliness SLA) and escalates
  to the compliance lead if the workflow is still `human_approval_pending`.
- **`compliance-escalation-workflow.json`** — Event Grid webhook subscriber.
  Handles the Event Grid subscription-validation handshake, then emails the
  compliance team on `GSK.EAIP.WorkflowRejected`.

Both are deployed by `infrastructure/bicep/modules/logic-apps.bicep`, which
loads these JSON files directly via Bicep's `loadJsonContent()` — the
definitions here are the single source of truth, not a copy.

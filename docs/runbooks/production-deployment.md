# Production Deployment Runbook

## Prerequisites (one-time, per subscription)

1. Run `infrastructure/scripts/register-resource-providers.sh` against the
   target subscription.
2. Deploy management group governance policies:
   `az deployment mg create --management-group-id f925cb5d-7c65-4b54-a7b0-b29866a47797 ...`
   (see `infrastructure/bicep/policies/management-group-policies.bicep`).
3. Fill in the real Entra ID tenant ID, the `gsk-eaip-db-admins` group object
   ID, and both App Registration client IDs (API audience + frontend SPA) in
   `infrastructure/bicep/environments/prod.bicepparam` — these are
   placeholder `00000000-...` GUIDs until then.
4. Create the `production-approval` GitHub Environment with required
   reviewers configured (Settings → Environments).

## Deploying a new environment

```bash
./infrastructure/scripts/deploy-landing-zone.sh prod --what-if   # review first
./infrastructure/scripts/deploy-landing-zone.sh prod             # apply
```

This deploys all 9 resource groups and every module in `main.bicep`.
Container Apps initially run a placeholder image
(`mcr.microsoft.com/k8se/quickstart:latest`) — the CI/CD pipeline's stage 6
("Deploy Backend") pushes the real backend/agents images on the next run.

## Database migrations

Alembic migrations do not run automatically as part of `main.bicep` (schema
changes should never be silently applied by infrastructure deploys). Run
them explicitly after `DeployInfrastructure` and before traffic is routed
to a new revision:

```bash
cd backend && alembic upgrade head
```

(Requires `AZURE_POSTGRES_HOST` env var and either Managed Identity or
`az login` — see `backend/alembic/env.py`.)

## Blue/Green / safe rollout

Container Apps `activeRevisionsMode: 'Multiple'` is set on both the backend
and agents apps specifically so a new revision can be validated
(`az containerapp revision`) before shifting traffic weight — the CI
pipeline currently does a direct `az containerapp update` (single-revision
cutover) for dev/test; production rollouts should route traffic manually
via revision weights until a canary step is added (tracked in
[`roadmap.md`](../architecture/roadmap.md)).

## Rollback

```bash
az containerapp revision list --name ca-backend-gsk-eaip-prod-uks --resource-group rg-gsk-eaip-prod-uks-compute
az containerapp ingress traffic set --name ca-backend-gsk-eaip-prod-uks --resource-group rg-gsk-eaip-prod-uks-compute --revision-weight <previous-revision>=100
```

## Backup & Disaster Recovery

- **Cosmos DB**: continuous backup, 30-day PITR (`backupPolicy.type:
  'Continuous'`, `Continuous30Days` tier). Prod additionally enables
  multi-region write to `ukwest` (`enableHighAvailability` param).
- **PostgreSQL**: 35-day backup retention, geo-redundant; zone-redundant HA
  in prod.
- **Storage**: zone-redundant (ZRS), blob versioning + 30-day soft delete.
- **Container Registry**: zone-redundant, geo-replication-ready (Premium SKU).

## Post-deployment verification

Run the smoke test suite manually against the new environment if not
relying on the CI pipeline's stage 8:

```bash
SMOKE_TEST_API_BASE_URL=https://<apim-gateway-url> pytest tests/e2e/smoke_test.py -v
```

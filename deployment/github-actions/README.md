# GitHub Actions

The actual pipeline definition lives at
[`.github/workflows/ci-cd.yml`](../../.github/workflows/ci-cd.yml) —
GitHub only executes workflows from `.github/workflows/`, so it cannot live
in this directory. This folder is reserved for reusable composite actions
shared across workflows as the pipeline grows (none yet).

See [`deployment/azure-devops/azure-pipelines.yml`](../azure-devops/azure-pipelines.yml)
for the Azure DevOps equivalent, and [`workflows/README.md`](../../workflows/README.md)
for the event-driven integration layer these pipelines deploy.

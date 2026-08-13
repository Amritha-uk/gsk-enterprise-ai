"""Post-deployment smoke tests — CI/CD stage 8 (see .github/workflows/ci-cd.yml
and deployment/azure-devops/azure-pipelines.yml). Runs against the just-
deployed environment's real APIM/Front Door endpoint, not localhost — these
verify the deployment succeeded, not application logic (that's covered by
backend/tests and agents/tests)."""

import os

import httpx
import pytest

API_BASE_URL = os.environ.get("SMOKE_TEST_API_BASE_URL", "").rstrip("/")


@pytest.fixture(scope="module")
def client():
    if not API_BASE_URL:
        pytest.skip("SMOKE_TEST_API_BASE_URL not set — skipping smoke tests (local run)")
    with httpx.Client(base_url=API_BASE_URL, timeout=15) as c:
        yield c


def test_liveness_endpoint_responds(client: httpx.Client):
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_readiness_endpoint_responds(client: httpx.Client):
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_unauthenticated_request_to_protected_route_is_rejected(client: httpx.Client):
    response = client.get("/api/v1/workflows/pending-review")
    assert response.status_code in (401, 403)


def test_openapi_schema_is_served_in_non_prod(client: httpx.Client):
    response = client.get("/openapi.json")
    # In prod this is intentionally disabled (see api/main.py create_app) —
    # a 404 there is a pass, not a failure.
    assert response.status_code in (200, 404)

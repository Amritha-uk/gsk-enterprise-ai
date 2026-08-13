"""API test for the liveness/readiness endpoints. These are dependency-free
by design (see api/v1/routes/health.py) so Container Apps probes never flap
due to a slow downstream — but app startup still constructs the full DI
container (api/dependencies/container.py), so this test supplies fake-but-
syntactically-valid endpoint values for every required setting. Azure SDK
client constructors are lazy (no network I/O until first call), which is
what makes this work fully offline; re-verify against the installed SDK
versions in CI if this ever starts making real calls during construction."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(monkeypatch):
    fake_env = {
        "AZURE_KEY_VAULT_URI": "https://kv-fake.vault.azure.net/",
        "AZURE_COSMOS_ENDPOINT": "https://cosmos-fake.documents.azure.com:443/",
        "AZURE_OPENAI_ENDPOINT": "https://oai-fake.openai.azure.com/",
        "AZURE_AI_SEARCH_ENDPOINT": "https://srch-fake.search.windows.net",
        "AZURE_SERVICE_BUS_NAMESPACE": "sb-fake.servicebus.windows.net",
        "AZURE_EVENT_GRID_TOPIC_ENDPOINT": "https://evgt-fake.uksouth-1.eventgrid.azure.net/api/events",
        "AZURE_STORAGE_ACCOUNT_URL": "https://stfake.blob.core.windows.net",
        "AZURE_POSTGRES_HOST": "psql-fake.postgres.database.azure.com",
    }
    for key, value in fake_env.items():
        monkeypatch.setenv(key, value)

    from core.config import get_settings

    get_settings.cache_clear()

    from api.main import create_app

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    get_settings.cache_clear()


def test_liveness_returns_alive(client: TestClient):
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_readiness_returns_ready(client: TestClient):
    response = client.get("/health/ready")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_protected_route_requires_authorization_header(client: TestClient):
    response = client.get("/api/v1/documents/some-id")
    assert response.status_code == 403 or response.status_code == 401

"""Load test — run with: locust -f locustfile.py --host https://<apim-gateway>
Exercises the unauthenticated health endpoints (safe for anonymous load) plus
an authenticated read path using a pre-acquired bearer token (see
LOAD_TEST_BEARER_TOKEN) to validate Container Apps autoscaling rules
(infrastructure/bicep/modules/container-apps.bicep scale.rules) under load."""

import os

from locust import HttpUser, between, task

_BEARER_TOKEN = os.environ.get("LOAD_TEST_BEARER_TOKEN", "")


class PlatformUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self) -> None:
        self.auth_headers = {"Authorization": f"Bearer {_BEARER_TOKEN}"} if _BEARER_TOKEN else {}

    @task(5)
    def health_check(self) -> None:
        self.client.get("/health/live", name="/health/live")

    @task(3)
    def readiness_check(self) -> None:
        self.client.get("/health/ready", name="/health/ready")

    @task(2)
    def list_pending_reviews(self) -> None:
        if not self.auth_headers:
            return
        self.client.get(
            "/api/v1/workflows/pending-review",
            headers=self.auth_headers,
            name="/api/v1/workflows/pending-review",
        )

"""In-memory fakes for the ingestion pipeline's Azure dependencies —
mirrors the pattern in backend/tests/integration/fakes.py: implement the
real interface faithfully, no Azure calls."""

from azure.core.exceptions import ResourceNotFoundError


class FakeBlobClient:
    def __init__(self, fail_containers: set[str] | None = None) -> None:
        self.uploads: dict[str, bytes] = {}
        self._fail_containers = fail_containers or set()

    async def upload(self, container: str, blob_name: str, data: bytes, content_type: str) -> str:
        if container in self._fail_containers:
            raise RuntimeError(f"simulated upload failure for container {container}")
        key = f"{container}/{blob_name}"
        self.uploads[key] = data
        return f"https://fake.blob.core.windows.net/{key}"

    async def download(self, container: str, blob_name: str) -> bytes:
        key = f"{container}/{blob_name}"
        if key not in self.uploads:
            # Matches azure-storage-blob's real download_blob() behavior for
            # a missing blob — DeltaLinkStore.get() depends on this exact
            # exception type to distinguish "no checkpoint yet" from a real error.
            raise ResourceNotFoundError(f"fake blob not found: {key}")
        return self.uploads[key]


class FakeContainer:
    def __init__(self) -> None:
        self.items: dict[str, dict] = {}

    async def upsert_item(self, item: dict) -> None:
        self.items[item["id"]] = item

    async def create_item(self, item: dict) -> None:
        if item["id"] in self.items:
            raise ValueError("duplicate id")
        self.items[item["id"]] = item


class FakeCosmosClientFactory:
    def __init__(self) -> None:
        self._containers: dict[str, FakeContainer] = {}

    def container(self, name: str) -> FakeContainer:
        if name not in self._containers:
            self._containers[name] = FakeContainer()
        return self._containers[name]


class FakeDocumentIntelligenceClient:
    async def extract_text(self, document_bytes: bytes) -> str:
        return "extracted text placeholder"


class FakeServiceBusPublisher:
    def __init__(self) -> None:
        self.published: list[tuple[str, dict]] = []

    async def publish_to_queue(self, queue_name: str, payload: dict, correlation_id: str | None = None) -> None:
        self.published.append((queue_name, payload))


class FakeGraphClient:
    """Scripted responses keyed by request path — enough to drive the
    mailbox/SharePoint pollers without a real Graph endpoint."""

    def __init__(self, responses: dict[str, dict], byte_responses: dict[str, bytes] | None = None) -> None:
        self._responses = responses
        self._byte_responses = byte_responses or {}
        self.get_calls: list[str] = []

    async def get(self, path: str, params: dict | None = None) -> dict:
        self.get_calls.append(path)
        return self._responses[path]

    async def get_bytes(self, path: str) -> bytes:
        self.get_calls.append(path)
        return self._byte_responses[path]

    async def delta_query(self, path: str, params: dict | None = None) -> tuple[list[dict], str | None]:
        self.get_calls.append(path)
        response = self._responses[path]
        return response.get("value", []), response.get("@odata.deltaLink")

import pytest

from ingestion.document_ingestion import IngestionPipeline
from ingestion.sharepoint_poller import poll_sharepoint
from ingestion.state_store import DeltaLinkStore

from .fakes import (
    FakeBlobClient,
    FakeCosmosClientFactory,
    FakeDocumentIntelligenceClient,
    FakeGraphClient,
    FakeServiceBusPublisher,
)

_SITE_ID = "gsk.sharepoint.com,site-guid,web-guid"
_DRIVE_ID = "drive-guid"
_DELTA_PATH = f"/drives/{_DRIVE_ID}/root/delta"


def _build_pipeline():
    blob = FakeBlobClient()
    cosmos = FakeCosmosClientFactory()
    return IngestionPipeline(blob, cosmos, FakeDocumentIntelligenceClient(), FakeServiceBusPublisher()), cosmos


@pytest.mark.asyncio
async def test_new_file_is_ingested():
    graph = FakeGraphClient(
        responses={
            _DELTA_PATH: {
                "value": [
                    {
                        "id": "item-1",
                        "name": "regulatory-guidance.pdf",
                        "file": {"mimeType": "application/pdf"},
                    }
                ],
                "@odata.deltaLink": f"{_DELTA_PATH}?token=abc",
            }
        },
        byte_responses={f"/drives/{_DRIVE_ID}/items/item-1/content": b"%PDF-1.4 fake"},
    )
    pipeline, cosmos = _build_pipeline()
    state_store = DeltaLinkStore(FakeBlobClient())

    count = await poll_sharepoint(_SITE_ID, _DRIVE_ID, graph, pipeline, state_store)

    assert count == 1
    document = list(cosmos.container("document-metadata").items.values())[0]
    assert document["title"] == "regulatory-guidance.pdf"
    assert document["source_channel"] == "sharepoint"


@pytest.mark.asyncio
async def test_folder_entries_and_deletions_are_skipped():
    graph = FakeGraphClient(
        responses={
            _DELTA_PATH: {
                "value": [
                    {"id": "folder-1", "name": "Archive", "folder": {"childCount": 3}},
                    {"id": "item-2", "@removed": {"reason": "deleted"}},
                ],
                "@odata.deltaLink": f"{_DELTA_PATH}?token=xyz",
            }
        }
    )
    pipeline, cosmos = _build_pipeline()
    state_store = DeltaLinkStore(FakeBlobClient())

    count = await poll_sharepoint(_SITE_ID, _DRIVE_ID, graph, pipeline, state_store)

    assert count == 0
    assert cosmos.container("document-metadata").items == {}

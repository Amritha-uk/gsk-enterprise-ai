import base64

import pytest

from ingestion.document_ingestion import IngestionPipeline
from ingestion.mailbox_poller import poll_mailbox
from ingestion.state_store import DeltaLinkStore

from .fakes import (
    FakeBlobClient,
    FakeCosmosClientFactory,
    FakeDocumentIntelligenceClient,
    FakeGraphClient,
    FakeServiceBusPublisher,
)

_MAILBOX = "regulatory-submissions@gsk.com"
_DELTA_PATH = f"/users/{_MAILBOX}/mailFolders/inbox/messages/delta"


def _build_pipeline():
    blob = FakeBlobClient()
    cosmos = FakeCosmosClientFactory()
    return IngestionPipeline(blob, cosmos, FakeDocumentIntelligenceClient(), FakeServiceBusPublisher()), cosmos


@pytest.mark.asyncio
async def test_first_run_ingests_message_body_and_saves_delta_link():
    graph = FakeGraphClient(
        responses={
            _DELTA_PATH: {
                "value": [
                    {
                        "id": "msg-1",
                        "subject": "Stability Report",
                        "body": {"content": "Please review the attached stability data."},
                        "hasAttachments": False,
                    }
                ],
                "@odata.deltaLink": f"{_DELTA_PATH}?token=abc123",
            }
        }
    )
    pipeline, cosmos = _build_pipeline()
    blob_for_state = FakeBlobClient()
    state_store = DeltaLinkStore(blob_for_state)

    count = await poll_mailbox(_MAILBOX, graph, pipeline, state_store)

    assert count == 1
    documents = cosmos.container("document-metadata").items
    assert len(documents) == 1
    assert list(documents.values())[0]["source_channel"] == "email"
    assert await state_store.get("mailbox") == f"{_DELTA_PATH}?token=abc123"


@pytest.mark.asyncio
async def test_message_with_attachment_ingests_both_body_and_attachment():
    attachment_content = base64.b64encode(b"fake pdf bytes").decode()
    graph = FakeGraphClient(
        responses={
            _DELTA_PATH: {
                "value": [
                    {
                        "id": "msg-2",
                        "subject": "Labeling Update",
                        "body": {"content": "See attached."},
                        "hasAttachments": True,
                    }
                ],
                "@odata.deltaLink": f"{_DELTA_PATH}?token=xyz",
            },
            f"/users/{_MAILBOX}/messages/msg-2/attachments": {
                "value": [
                    {
                        "@odata.type": "#microsoft.graph.fileAttachment",
                        "id": "att-1",
                        "name": "label.pdf",
                        "contentType": "application/pdf",
                        "contentBytes": attachment_content,
                    }
                ]
            },
        }
    )
    pipeline, cosmos = _build_pipeline()
    state_store = DeltaLinkStore(FakeBlobClient())

    count = await poll_mailbox(_MAILBOX, graph, pipeline, state_store)

    assert count == 2  # body + attachment
    titles = {d["title"] for d in cosmos.container("document-metadata").items.values()}
    assert "label.pdf" in titles


@pytest.mark.asyncio
async def test_removed_message_is_skipped():
    graph = FakeGraphClient(
        responses={
            _DELTA_PATH: {
                "value": [{"id": "msg-3", "@removed": {"reason": "deleted"}}],
                "@odata.deltaLink": f"{_DELTA_PATH}?token=deleted-case",
            }
        }
    )
    pipeline, cosmos = _build_pipeline()
    state_store = DeltaLinkStore(FakeBlobClient())

    count = await poll_mailbox(_MAILBOX, graph, pipeline, state_store)

    assert count == 0
    assert cosmos.container("document-metadata").items == {}


@pytest.mark.asyncio
async def test_second_run_resumes_from_saved_delta_link():
    resume_path = f"{_DELTA_PATH}?token=resume-here"
    graph = FakeGraphClient(
        responses={
            resume_path: {
                "value": [
                    {
                        "id": "msg-4",
                        "subject": "New since last poll",
                        "body": {"content": "content"},
                        "hasAttachments": False,
                    }
                ],
                "@odata.deltaLink": f"{_DELTA_PATH}?token=next",
            }
        }
    )
    pipeline, cosmos = _build_pipeline()
    blob = FakeBlobClient()
    state_store = DeltaLinkStore(blob)
    await state_store.save("mailbox", resume_path)

    count = await poll_mailbox(_MAILBOX, graph, pipeline, state_store)

    assert count == 1
    assert graph.get_calls == [resume_path]  # resumed from the saved link, not a fresh scan
    assert await state_store.get("mailbox") == f"{_DELTA_PATH}?token=next"

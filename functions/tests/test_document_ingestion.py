import pytest

from ingestion.document_ingestion import IngestionPipeline

from .fakes import (
    FakeBlobClient,
    FakeCosmosClientFactory,
    FakeDocumentIntelligenceClient,
    FakeServiceBusPublisher,
)


def _build_pipeline(blob_client=None):
    blob = blob_client or FakeBlobClient()
    cosmos = FakeCosmosClientFactory()
    doc_intel = FakeDocumentIntelligenceClient()
    service_bus = FakeServiceBusPublisher()
    pipeline = IngestionPipeline(blob, cosmos, doc_intel, service_bus)
    return pipeline, blob, cosmos, service_bus


@pytest.mark.asyncio
async def test_ingest_single_pdf_creates_one_document_and_publishes_event():
    pipeline, blob, cosmos, service_bus = _build_pipeline()

    document_ids = await pipeline.ingest(
        filename="submission.pdf",
        content_type="application/pdf",
        data=b"%PDF-1.4 fake content",
        source_channel="email",
        source_reference="message-123",
        actor_id="system:email-ingestion:test@gsk.com",
    )

    assert len(document_ids) == 1
    document = cosmos.container("document-metadata").items[document_ids[0]]
    assert document["status"] == "uploaded"
    assert document["source_channel"] == "email"
    assert document["source_reference"] == "message-123"
    assert len(service_bus.published) == 1
    assert service_bus.published[0][0] == "q-document-ingested"

    audit_events = list(cosmos.container("audit-events").items.values())
    assert len(audit_events) == 1
    assert audit_events[0]["entity_id"] == document_ids[0]
    assert audit_events[0]["actor_type"] == "system"


@pytest.mark.asyncio
async def test_ingest_zip_batch_creates_one_document_per_member():
    import zipfile
    from io import BytesIO

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("a.pdf", "fake pdf")
        zf.writestr("b.txt", "fake text")
    pipeline, _blob, cosmos, _sb = _build_pipeline()

    document_ids = await pipeline.ingest(
        filename="batch.zip",
        content_type="application/zip",
        data=buffer.getvalue(),
        source_channel="sharepoint",
        source_reference="drives/x/items/y",
        actor_id="system:sharepoint-ingestion",
    )

    assert len(document_ids) == 2
    titles = {cosmos.container("document-metadata").items[did]["title"] for did in document_ids}
    assert titles == {"a.pdf", "b.txt"}


@pytest.mark.asyncio
async def test_ingest_email_body_and_attachment_both_become_documents():
    eml_bytes = (
        b"Subject: Regulatory Submission\r\n"
        b'Content-Type: multipart/mixed; boundary="B"\r\n\r\n'
        b"--B\r\n"
        b"Content-Type: text/plain\r\n\r\n"
        b"Please see attached.\r\n"
        b"--B\r\n"
        b'Content-Type: application/pdf\r\n'
        b'Content-Disposition: attachment; filename="evidence.pdf"\r\n\r\n'
        b"fake pdf bytes\r\n"
        b"--B--"
    )
    pipeline, _blob, cosmos, service_bus = _build_pipeline()

    document_ids = await pipeline.ingest(
        filename="incoming.eml",
        content_type="message/rfc822",
        data=eml_bytes,
        source_channel="email",
        source_reference="message-456",
        actor_id="system:email-ingestion:test@gsk.com",
    )

    assert len(document_ids) == 2  # body + one attachment
    titles = {cosmos.container("document-metadata").items[did]["title"] for did in document_ids}
    assert "evidence.pdf" in titles
    assert len(service_bus.published) == 2


@pytest.mark.asyncio
async def test_upload_failure_quarantines_instead_of_crashing():
    pipeline, _blob, cosmos, service_bus = _build_pipeline(
        blob_client=FakeBlobClient(fail_containers={"source-documents"})
    )

    document_ids = await pipeline.ingest(
        filename="broken.pdf",
        content_type="application/pdf",
        data=b"fake",
        source_channel="email",
        source_reference="message-789",
        actor_id="system:email-ingestion:test@gsk.com",
    )

    assert len(document_ids) == 1
    document = cosmos.container("document-metadata").items[document_ids[0]]
    assert document["status"] == "quarantined"
    assert document["metadata"]["quarantine_reason"]
    # A quarantined document must never trigger a workflow.
    assert service_bus.published == []

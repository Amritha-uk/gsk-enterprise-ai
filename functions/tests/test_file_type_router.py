"""Pure logic tests for ingestion/file_type_router.py — no Azure calls, no
network, so these run in milliseconds and need nothing beyond the stdlib
+ the module under test."""

import zipfile
from io import BytesIO

from ingestion.file_type_router import (
    ExtractionMethod,
    classify_file,
    expand_if_archive,
    parse_eml,
)


def test_pdf_routes_to_document_intelligence():
    routed = classify_file("submission.pdf", "application/pdf", b"%PDF-1.4 fake")
    assert routed.extraction_method == ExtractionMethod.DOCUMENT_INTELLIGENCE


def test_docx_routes_to_document_intelligence_even_with_generic_content_type():
    # Common real-world case: an email attachment arrives with
    # content_type="application/octet-stream" despite being a real .docx.
    routed = classify_file("label-update.docx", "application/octet-stream", b"fake docx bytes")
    assert routed.extraction_method == ExtractionMethod.DOCUMENT_INTELLIGENCE


def test_txt_routes_to_plain_text():
    routed = classify_file("notes.txt", "text/plain", b"hello world")
    assert routed.extraction_method == ExtractionMethod.PLAIN_TEXT


def test_csv_routes_to_plain_text_by_extension():
    routed = classify_file("data.csv", "application/octet-stream", b"a,b,c\n1,2,3")
    assert routed.extraction_method == ExtractionMethod.PLAIN_TEXT


def test_eml_routes_to_email_message():
    routed = classify_file("forwarded.eml", "message/rfc822", b"Subject: test\r\n\r\nbody")
    assert routed.extraction_method == ExtractionMethod.EMAIL_MESSAGE


def test_unknown_extension_fails_open_to_document_intelligence():
    # The router never silently drops a file — anything unrecognized still
    # gets a real extraction attempt rather than being skipped.
    routed = classify_file("mystery-file.xyz", "", b"whatever bytes")
    assert routed.extraction_method == ExtractionMethod.DOCUMENT_INTELLIGENCE


def test_expand_if_archive_returns_single_item_for_non_zip():
    expanded = expand_if_archive("report.pdf", b"%PDF-1.4 fake")
    assert len(expanded) == 1
    assert expanded[0].filename == "report.pdf"


def test_expand_if_archive_expands_zip_members():
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("a.pdf", "fake pdf content")
        zf.writestr("b.txt", "fake text content")
    zip_bytes = buffer.getvalue()

    expanded = expand_if_archive("batch.zip", zip_bytes)

    assert len(expanded) == 2
    filenames = {f.filename for f in expanded}
    assert filenames == {"a.pdf", "b.txt"}
    methods = {f.filename: f.extraction_method for f in expanded}
    assert methods["a.pdf"] == ExtractionMethod.DOCUMENT_INTELLIGENCE
    assert methods["b.txt"] == ExtractionMethod.PLAIN_TEXT


def test_expand_if_archive_skips_directory_entries():
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("folder/", "")  # a directory entry, no content
        zf.writestr("folder/file.txt", "content")
    zip_bytes = buffer.getvalue()

    expanded = expand_if_archive("batch.zip", zip_bytes)

    assert len(expanded) == 1
    assert expanded[0].filename == "folder/file.txt"


def test_parse_eml_extracts_plain_text_body_single_part():
    raw = b"Subject: Hello\r\nContent-Type: text/plain\r\n\r\nThis is the body."
    parsed = parse_eml(raw)
    assert parsed.subject == "Hello"
    assert "This is the body." in parsed.body_text
    assert parsed.attachments == []


def test_parse_eml_extracts_multipart_body_and_attachment():
    raw = (
        b"Subject: Multipart Test\r\n"
        b'Content-Type: multipart/mixed; boundary="BOUNDARY"\r\n\r\n'
        b"--BOUNDARY\r\n"
        b"Content-Type: text/plain\r\n\r\n"
        b"Body text here.\r\n"
        b"--BOUNDARY\r\n"
        b'Content-Type: application/pdf\r\n'
        b'Content-Disposition: attachment; filename="attached.pdf"\r\n\r\n'
        b"fake pdf bytes\r\n"
        b"--BOUNDARY--"
    )
    parsed = parse_eml(raw)
    assert parsed.subject == "Multipart Test"
    assert "Body text here." in parsed.body_text
    assert len(parsed.attachments) == 1
    assert parsed.attachments[0][0] == "attached.pdf"

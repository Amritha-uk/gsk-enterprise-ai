"""Routes an ingested file to the right text-extraction path based on its
actual content, not just its declared content-type/extension (email
attachments and SharePoint files routinely have wrong or missing MIME
types). This is pure, dependency-light logic — no Azure calls — so it's
fully unit-testable (see functions/tests/test_file_type_router.py).

Zip batches are expanded one level (not recursively) — a zipped folder of
regulatory PDFs is a common submission pattern; a zip containing another
zip is treated as opaque and sent to Document Intelligence as-is, which
will simply fail to extract meaningful text and the item gets quarantined
downstream (see ingestion/document_ingestion.py)."""

import zipfile
from dataclasses import dataclass
from email import message_from_bytes
from email.message import Message
from enum import StrEnum
from io import BytesIO


class ExtractionMethod(StrEnum):
    DOCUMENT_INTELLIGENCE = "document_intelligence"  # PDF, images, Office docs
    PLAIN_TEXT = "plain_text"  # .txt, .csv
    EMAIL_MESSAGE = "email_message"  # .eml (RFC 822); Outlook .msg is unsupported, see NOTE below


@dataclass(frozen=True)
class RoutedFile:
    filename: str
    content_type: str
    data: bytes
    extraction_method: ExtractionMethod


_DOCUMENT_INTELLIGENCE_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt",
    ".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".heif",
}
_PLAIN_TEXT_EXTENSIONS = {".txt", ".csv", ".md"}
_EMAIL_EXTENSIONS = {".eml"}
_ARCHIVE_EXTENSIONS = {".zip"}


def _extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return "." + filename.rsplit(".", 1)[-1].lower()


def classify_file(filename: str, content_type: str, data: bytes) -> RoutedFile:
    ext = _extension(filename)

    if ext in _EMAIL_EXTENSIONS or content_type == "message/rfc822":
        return RoutedFile(filename, content_type, data, ExtractionMethod.EMAIL_MESSAGE)

    if ext in _PLAIN_TEXT_EXTENSIONS or content_type.startswith("text/"):
        return RoutedFile(filename, content_type, data, ExtractionMethod.PLAIN_TEXT)

    # Default: everything else (including unrecognized extensions, since
    # Document Intelligence's prebuilt-layout model handles a wide format
    # range and fails gracefully on genuinely unsupported input) goes to
    # Document Intelligence — the router fails OPEN to OCR, not closed to
    # silently dropping a document, matching the platform's "quarantine
    # rather than discard" posture (see Document.quarantine()).
    return RoutedFile(filename, content_type, data, ExtractionMethod.DOCUMENT_INTELLIGENCE)


def expand_if_archive(filename: str, data: bytes) -> list[RoutedFile]:
    """Expands a single-level zip into its member files, classifying each.
    Returns [classify_file(filename, ...)] unchanged if `filename` isn't a
    zip archive."""
    if _extension(filename) not in _ARCHIVE_EXTENSIONS:
        return [classify_file(filename, "application/octet-stream", data)]

    expanded: list[RoutedFile] = []
    with zipfile.ZipFile(BytesIO(data)) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            member_bytes = archive.read(info)
            expanded.append(classify_file(info.filename, "application/octet-stream", member_bytes))
    return expanded


@dataclass(frozen=True)
class ParsedEmail:
    subject: str
    body_text: str
    attachments: list[tuple[str, bytes]]  # (filename, content) pairs


def parse_eml(data: bytes) -> ParsedEmail:
    """Parses an RFC 822 (.eml) message into body text + attachments.

    NOTE: Outlook's native .msg format (OLE2/CFBF binary, not RFC 822) is
    NOT handled here — Microsoft Graph's mailbox API returns messages as
    JSON with attachments already split out (see
    ingestion/mailbox_poller.py), so this parser only matters for .eml
    files arriving as *attachments* (e.g. a forwarded message) or from
    SharePoint. A dedicated .msg parser (e.g. `extract-msg`) is a roadmap
    item if raw .msg files start arriving through SharePoint uploads."""
    msg: Message = message_from_bytes(data)
    subject = msg.get("Subject", "")
    body_parts: list[str] = []
    attachments: list[tuple[str, bytes]] = []

    if msg.is_multipart():
        for part in msg.walk():
            disposition = str(part.get("Content-Disposition", ""))
            if "attachment" in disposition:
                filename = part.get_filename() or "unnamed-attachment"
                payload = part.get_payload(decode=True)
                if payload:
                    attachments.append((filename, payload))
            elif part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    body_parts.append(payload.decode(part.get_content_charset() or "utf-8", errors="replace"))
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            body_parts.append(payload.decode(msg.get_content_charset() or "utf-8", errors="replace"))

    return ParsedEmail(subject=subject, body_text="\n\n".join(body_parts), attachments=attachments)

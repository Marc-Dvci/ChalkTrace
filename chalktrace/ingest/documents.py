from __future__ import annotations

import hashlib
import io
import re
import stat
import zipfile
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import PurePosixPath

from defusedxml import ElementTree
from pypdf import PdfReader

from chalktrace.contracts.models import SourceSpan
from chalktrace.ingest.pipeline import parse_course_document

MAX_ARCHIVE_ENTRIES = 2500
MAX_PDF_PAGES = 1500
SUPPORTED_TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".csv",
    ".json",
    ".yaml",
    ".yml",
    ".rst",
}
SUPPORTED_HTML_EXTENSIONS = {".html", ".htm", ".xhtml"}
SUPPORTED_XML_EXTENSIONS = {".xml", ".qti"}
SUPPORTED_ARCHIVE_EXTENSIONS = {".zip", ".imscc", ".mbz"}


class CourseExtractionError(ValueError):
    """A stable, non-sensitive source extraction failure."""


@dataclass(frozen=True)
class ExtractedDocument:
    title: str
    media_type: str
    text: str
    confidence: float


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: list[str] = []
        self._ignored_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        del attrs
        if tag in {"script", "style", "noscript"}:
            self._ignored_depth += 1
        elif tag in {"p", "div", "section", "article", "li", "br", "h1", "h2", "h3", "h4"}:
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self._ignored_depth:
            self._ignored_depth -= 1
        elif tag in {"p", "div", "section", "article", "li", "h1", "h2", "h3", "h4"}:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._ignored_depth:
            self._parts.append(data)

    def text(self) -> str:
        joined = "".join(self._parts).replace("\x00", "")
        lines = [re.sub(r"\s+", " ", line).strip() for line in joined.splitlines()]
        return "\n\n".join(line for line in lines if line)


def _sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _decode(data: bytes) -> tuple[str, float]:
    for encoding, confidence in (("utf-8-sig", 1.0), ("utf-16", 0.92), ("cp1252", 0.8)):
        try:
            return data.decode(encoding).replace("\x00", ""), confidence
        except UnicodeDecodeError:
            continue
    raise CourseExtractionError("The text encoding is not supported")


def _html_document(title: str, data: bytes) -> ExtractedDocument:
    source, confidence = _decode(data)
    parser = _TextExtractor()
    parser.feed(source)
    text = parser.text()
    if not text:
        raise CourseExtractionError(f"No readable text was found in {title}")
    return ExtractedDocument(title, "text/html", text, min(confidence, 0.98))


def _xml_document(title: str, data: bytes) -> ExtractedDocument:
    if len(data) > 20 * 1024 * 1024:
        raise CourseExtractionError(f"XML resource {title} exceeds the safe extraction limit")
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError as exc:
        raise CourseExtractionError(f"XML resource {title} is malformed") from exc
    text = "\n\n".join(
        normalized
        for value in root.itertext()
        if (normalized := re.sub(r"\s+", " ", value).strip())
    )
    if not text:
        raise CourseExtractionError(f"No readable text was found in {title}")
    return ExtractedDocument(title, "application/xml", text, 0.95)


def _pdf_documents(title: str, data: bytes) -> tuple[ExtractedDocument, ...]:
    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
    except Exception as exc:
        raise CourseExtractionError("The PDF could not be opened") from exc
    if reader.is_encrypted:
        try:
            unlocked = reader.decrypt("")
        except Exception as exc:
            raise CourseExtractionError("Password-protected PDFs must be unlocked before upload") from exc
        if not unlocked:
            raise CourseExtractionError("Password-protected PDFs must be unlocked before upload")
    if len(reader.pages) > MAX_PDF_PAGES:
        raise CourseExtractionError(f"PDFs are limited to {MAX_PDF_PAGES} pages per upload")
    pages: list[ExtractedDocument] = []
    for index, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text(extraction_mode="layout") or "").replace("\x00", "").strip()
        except Exception:
            text = (page.extract_text() or "").replace("\x00", "").strip()
        if text:
            pages.append(ExtractedDocument(f"{title} · page {index}", "application/pdf", text, 0.92))
    if not pages:
        raise CourseExtractionError(
            "The PDF contains no extractable text; run OCR before importing a scanned document"
        )
    return tuple(pages)


def _safe_archive_member(info: zipfile.ZipInfo) -> bool:
    path = PurePosixPath(info.filename.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts or not path.parts:
        return False
    mode = info.external_attr >> 16
    return not (mode and stat.S_ISLNK(mode))


def _extension(name: str) -> str:
    return PurePosixPath(name.casefold()).suffix


def _extract_one(title: str, extension: str, data: bytes) -> tuple[ExtractedDocument, ...]:
    if extension == ".pdf":
        return _pdf_documents(title, data)
    if extension in SUPPORTED_HTML_EXTENSIONS:
        return (_html_document(title, data),)
    if extension in SUPPORTED_XML_EXTENSIONS:
        return (_xml_document(title, data),)
    if extension in SUPPORTED_TEXT_EXTENSIONS:
        text, confidence = _decode(data)
        if not text.strip():
            return ()
        media_type = "application/json" if extension == ".json" else "text/plain"
        return (ExtractedDocument(title, media_type, text.strip(), confidence),)
    return ()


def _archive_documents(filename: str, data: bytes, max_unpacked_bytes: int) -> tuple[ExtractedDocument, ...]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise CourseExtractionError("The LMS package is not a valid ZIP/Common Cartridge archive") from exc
    infos = [info for info in archive.infolist() if not info.is_dir()]
    if len(infos) > MAX_ARCHIVE_ENTRIES:
        raise CourseExtractionError(f"LMS packages are limited to {MAX_ARCHIVE_ENTRIES} files")
    total = sum(info.file_size for info in infos)
    if total > max_unpacked_bytes:
        raise CourseExtractionError("The expanded LMS package exceeds the safe upload limit")
    documents: list[ExtractedDocument] = []
    supported = SUPPORTED_TEXT_EXTENSIONS | SUPPORTED_HTML_EXTENSIONS | SUPPORTED_XML_EXTENSIONS | {".pdf"}
    for info in infos:
        if not _safe_archive_member(info):
            raise CourseExtractionError("The LMS package contains an unsafe file path or symbolic link")
        if info.file_size > max_unpacked_bytes:
            raise CourseExtractionError("An LMS package entry exceeds the safe upload limit")
        if info.compress_size and info.file_size > 1024 * 1024 and info.file_size / info.compress_size > 150:
            raise CourseExtractionError("The LMS package contains a suspicious compression ratio")
        extension = _extension(info.filename)
        if extension not in supported:
            continue
        try:
            documents.extend(
                _extract_one(f"{filename} · {info.filename}", extension, archive.read(info))
            )
        except CourseExtractionError:
            if extension in {".xml", ".qti"} and PurePosixPath(info.filename).name.casefold() in {
                "imsmanifest.xml",
                "moodle_backup.xml",
            }:
                continue
            raise
    if not documents:
        raise CourseExtractionError(
            "No supported text, HTML, XML/QTI, or PDF resources were found in the LMS package"
        )
    return tuple(documents)


def extract_course_upload(
    filename: str,
    data: bytes,
    *,
    media_type: str | None = None,
    max_unpacked_bytes: int = 100 * 1024 * 1024,
) -> tuple[ExtractedDocument, ...]:
    del media_type
    if not data:
        raise CourseExtractionError("The uploaded course file is empty")
    extension = _extension(filename)
    if extension in SUPPORTED_ARCHIVE_EXTENSIONS:
        return _archive_documents(filename, data, max_unpacked_bytes)
    extracted = _extract_one(filename, extension, data)
    if not extracted:
        supported = "PDF, IMS Common Cartridge/Canvas .imscc, Moodle .mbz, ZIP, HTML, XML/QTI, Markdown, text, CSV, JSON, and YAML"
        raise CourseExtractionError(f"Unsupported course file type. Supported formats: {supported}")
    return extracted


def upload_to_source_spans(filename: str, documents: tuple[ExtractedDocument, ...]) -> tuple[SourceSpan, ...]:
    spans: list[SourceSpan] = []
    identity = filename + "\n" + "\n".join(document.text for document in documents)
    upload_prefix = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:8]
    ordinal = 0
    for document in documents:
        parsed = parse_course_document(document.text, document_title=document.title)
        for source in parsed:
            ordinal += 1
            spans.append(
                source.model_copy(
                    update={
                        "span_id": f"src_{upload_prefix}_{ordinal:04d}",
                        "document_title": document.title,
                        "media_type": document.media_type,
                        "confidence": document.confidence,
                    }
                )
            )
    if not spans:
        raise CourseExtractionError("No bounded source regions could be produced from the upload")
    return tuple(spans)


def upload_hash(data: bytes) -> str:
    return _sha(data)

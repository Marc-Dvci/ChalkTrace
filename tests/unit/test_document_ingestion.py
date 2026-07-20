from __future__ import annotations

import io
import zipfile

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from chalktrace.ingest import (
    CourseExtractionError,
    extract_course_upload,
    upload_to_source_spans,
)


def _text_pdf(text: str) -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    stream = DecodedStreamObject()
    safe_text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream.set_data(f"BT /F1 12 Tf 72 720 Td ({safe_text}) Tj ET".encode("latin-1"))
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def test_pdf_text_becomes_content_addressed_source_regions() -> None:
    documents = extract_course_upload(
        "kinematics.pdf",
        _text_pdf("Acceleration describes the rate at which velocity changes over time."),
    )
    spans = upload_to_source_spans("kinematics.pdf", documents)

    assert len(documents) == 1
    assert "velocity changes" in documents[0].text
    assert spans[0].content_hash.startswith("sha256:")
    assert spans[0].span_id.startswith("src_")


def test_common_cartridge_extracts_html_and_qti_without_executing_markup() -> None:
    package = io.BytesIO()
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr(
            "lesson/index.html",
            "<h1>Newton's second law</h1><script>stealAnswers()</script>"
            "<p>Force equals mass times acceleration.</p>",
        )
        archive.writestr(
            "assessment/question.xml",
            "<item><prompt>Velocity is a vector quantity.</prompt></item>",
        )

    documents = extract_course_upload("course.imscc", package.getvalue())
    combined = "\n".join(document.text for document in documents)

    assert "Force equals mass times acceleration" in combined
    assert "Velocity is a vector quantity" in combined
    assert "stealAnswers" not in combined


def test_archive_path_traversal_is_rejected() -> None:
    package = io.BytesIO()
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("../outside.md", "This must never be extracted.")

    with pytest.raises(CourseExtractionError, match="unsafe file path"):
        extract_course_upload("course.mbz", package.getvalue())


def test_long_course_text_is_chunked_without_truncation() -> None:
    paragraphs = [f"Section {index}: " + ("grounded evidence " * 140) for index in range(12)]
    source = "\n\n".join(paragraphs)
    documents = extract_course_upload("course.md", source.encode())
    spans = upload_to_source_spans("course.md", documents)

    reconstructed = " ".join(span.text for span in spans)
    for index in range(12):
        assert f"Section {index}:" in reconstructed
    assert len(spans) > 12


def test_scanned_pdf_fails_with_actionable_ocr_message() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    output = io.BytesIO()
    writer.write(output)

    with pytest.raises(CourseExtractionError, match="run OCR"):
        extract_course_upload("scan.pdf", output.getvalue())

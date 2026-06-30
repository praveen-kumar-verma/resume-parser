"""Tests for document loaders."""

from pathlib import Path

import pytest

from resume_parser.document_loader import DocxLoader, DocumentLoader, PdfLoader
from resume_parser.exceptions import EmptyDocumentError, UnsupportedFormatError


def test_unsupported_format_raises(tmp_path: Path):
    bad_file = tmp_path / "resume.rtf"
    bad_file.write_text("dummy", encoding="utf-8")
    with pytest.raises(UnsupportedFormatError):
        DocumentLoader.for_path(bad_file)


def test_empty_pdf_raises(tmp_path: Path):
    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.write_bytes(b"")
    with pytest.raises(EmptyDocumentError):
        PdfLoader().load(empty_pdf)


def test_empty_docx_raises(tmp_path: Path):
    from docx import Document

    path = tmp_path / "empty.docx"
    Document().save(path)
    with pytest.raises(EmptyDocumentError):
        DocxLoader().load(path)

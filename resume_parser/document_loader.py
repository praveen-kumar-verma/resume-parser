"""Document loaders for PDF, DOCX, and DOC resume files."""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path

import docx2txt
import pdfplumber
from docx import Document

from resume_parser.constants import SUPPORTED_EXTENSIONS
from resume_parser.exceptions import (
    CorruptedDocumentError,
    DocumentLoadError,
    EmptyDocumentError,
    UnsupportedFormatError,
)

logger = logging.getLogger(__name__)


class DocumentLoader(ABC):
    """Common interface for resume document loaders."""

    @abstractmethod
    def load(self, path: Path) -> str:
        """Extract plain text from a document."""

    @staticmethod
    def for_path(path: Path) -> DocumentLoader:
        """Factory that returns the appropriate loader for a file extension."""
        extension = path.suffix.lower()
        if extension == ".pdf":
            return PdfLoader()
        if extension == ".docx":
            return DocxLoader()
        if extension == ".doc":
            return DocLoader()
        if extension == ".txt":
            return TextLoader()
        raise UnsupportedFormatError(
            f"Unsupported file format '{extension}'. "
            f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )


class PdfLoader(DocumentLoader):
    """Extract text from PDF files using pdfplumber."""

    def load(self, path: Path) -> str:
        if not path.exists():
            raise DocumentLoadError(f"File not found: {path}")
        if path.stat().st_size == 0:
            raise EmptyDocumentError(f"PDF file is empty: {path}")

        pages_text: list[str] = []
        try:
            with pdfplumber.open(path) as pdf:
                if not pdf.pages:
                    raise EmptyDocumentError(f"PDF has no pages: {path}")

                for index, page in enumerate(pdf.pages):
                    try:
                        page_text = page.extract_text() or ""
                    except Exception as exc:
                        logger.warning(
                            "Failed to extract text from PDF page %d in %s: %s",
                            index + 1,
                            path,
                            exc,
                        )
                        page_text = ""
                    if page_text.strip():
                        pages_text.append(page_text)
        except EmptyDocumentError:
            raise
        except Exception as exc:
            raise CorruptedDocumentError(f"Unable to read PDF '{path}': {exc}") from exc

        if not pages_text:
            raise EmptyDocumentError(
                f"No extractable text found in PDF '{path}'. "
                "The file may be scanned/image-only without OCR."
            )

        return "\n\n".join(pages_text)


class DocxLoader(DocumentLoader):
    """Extract text from DOCX files using python-docx with docx2txt fallback."""

    def load(self, path: Path) -> str:
        if not path.exists():
            raise DocumentLoadError(f"File not found: {path}")
        if path.stat().st_size == 0:
            raise EmptyDocumentError(f"DOCX file is empty: {path}")

        text = self._load_with_python_docx(path)
        if not text.strip():
            logger.info("python-docx returned empty text for %s; trying docx2txt", path)
            text = self._load_with_docx2txt(path)

        if not text.strip():
            raise EmptyDocumentError(f"No extractable text found in DOCX: {path}")

        return text

    def _load_with_python_docx(self, path: Path) -> str:
        try:
            document = Document(path)
            paragraphs = [para.text for para in document.paragraphs if para.text.strip()]
            table_text: list[str] = []
            for table in document.tables:
                for row in table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        table_text.append(" | ".join(cells))
            return "\n".join(paragraphs + table_text)
        except Exception as exc:
            logger.warning("python-docx failed for %s: %s", path, exc)
            return ""

    def _load_with_docx2txt(self, path: Path) -> str:
        try:
            return docx2txt.process(str(path)) or ""
        except Exception as exc:
            raise CorruptedDocumentError(f"Unable to read DOCX '{path}': {exc}") from exc


class DocLoader(DocumentLoader):
    """
    Extract text from legacy DOC files.

    Tries multiple backends in order: textract, antiword, LibreOffice conversion,
    then raw OLE text extraction as a last resort.
    """

    def load(self, path: Path) -> str:
        if not path.exists():
            raise DocumentLoadError(f"File not found: {path}")
        if path.stat().st_size == 0:
            raise EmptyDocumentError(f"DOC file is empty: {path}")

        strategies = (
            self._load_with_textract,
            self._load_with_antiword,
            self._load_with_libreoffice,
            self._load_with_ole_fallback,
        )

        errors: list[str] = []
        for strategy in strategies:
            try:
                text = strategy(path)
                if text and text.strip():
                    logger.info("DOC loaded via %s for %s", strategy.__name__, path)
                    return text
            except Exception as exc:
                errors.append(f"{strategy.__name__}: {exc}")
                logger.debug("DOC strategy %s failed: %s", strategy.__name__, exc)

        raise DocumentLoadError(
            f"Unable to extract text from DOC file '{path}'. "
            f"Attempted: {'; '.join(errors)}. "
            "Install antiword, LibreOffice, or textract system dependencies."
        )

    def _load_with_textract(self, path: Path) -> str:
        import textract

        raw = textract.process(str(path))
        return raw.decode("utf-8", errors="ignore")

    def _load_with_antiword(self, path: Path) -> str:
        antiword = shutil.which("antiword")
        if not antiword:
            raise DocumentLoadError("antiword binary not found on PATH")

        result = subprocess.run(
            [antiword, str(path)],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        if result.returncode != 0:
            raise DocumentLoadError(result.stderr.strip() or "antiword failed")
        return result.stdout

    def _load_with_libreoffice(self, path: Path) -> str:
        soffice = shutil.which("soffice") or shutil.which("libreoffice")
        if not soffice:
            raise DocumentLoadError("LibreOffice (soffice) not found on PATH")

        with tempfile.TemporaryDirectory() as tmp_dir:
            result = subprocess.run(
                [
                    soffice,
                    "--headless",
                    "--convert-to",
                    "txt:Text",
                    "--outdir",
                    tmp_dir,
                    str(path),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=120,
            )
            if result.returncode != 0:
                raise DocumentLoadError(result.stderr.strip() or "LibreOffice conversion failed")

            converted = Path(tmp_dir) / f"{path.stem}.txt"
            if not converted.exists():
                raise DocumentLoadError("LibreOffice did not produce output file")
            return converted.read_text(encoding="utf-8", errors="ignore")

    def _load_with_ole_fallback(self, path: Path) -> str:
        """
        Extract printable ASCII/UTF-16 strings from the binary DOC stream.

        This is a degraded fallback when no external converter is available.
        """
        data = path.read_bytes()
        ascii_strings = re.findall(rb"[\x20-\x7e]{4,}", data)
        utf16_strings = re.findall(rb"(?:[\x20-\x7e]\x00){4,}", data)

        decoded: list[str] = []
        decoded.extend(chunk.decode("ascii", errors="ignore") for chunk in ascii_strings)
        decoded.extend(chunk.decode("utf-16-le", errors="ignore") for chunk in utf16_strings)

        # Filter boilerplate and deduplicate while preserving order
        seen: set[str] = set()
        lines: list[str] = []
        for item in decoded:
            cleaned = item.strip()
            if len(cleaned) < 3 or cleaned in seen:
                continue
            seen.add(cleaned)
            lines.append(cleaned)

        return "\n".join(lines)


class TextLoader(DocumentLoader):
    """Load plain-text resumes (useful for testing and pre-extracted content)."""

    def load(self, path: Path) -> str:
        if not path.exists():
            raise DocumentLoadError(f"File not found: {path}")
        if path.stat().st_size == 0:
            raise EmptyDocumentError(f"Text file is empty: {path}")

        text = path.read_text(encoding="utf-8", errors="ignore")
        if not text.strip():
            raise EmptyDocumentError(f"No text content in file: {path}")
        return text


def load_document(path: Path | str) -> str:
    """Convenience function to load a resume document as plain text."""
    resolved = Path(path).resolve()
    loader = DocumentLoader.for_path(resolved)
    return loader.load(resolved)

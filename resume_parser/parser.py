"""High-level resume parser facade."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from resume_parser.document_loader import DocumentLoader, load_document
from resume_parser.exceptions import ExtractionError, ResumeParserError
from resume_parser.extractor import ResumeExtractor
from resume_parser.models import ParsedResume
from resume_parser.schemas import ExtractionConfig
from resume_parser.transformers import TransformerService
from resume_parser.utils import normalize_text

logger = logging.getLogger(__name__)


class ResumeParser:
    """
    Production entry point for parsing resume documents.

    Coordinates document loading, text preprocessing, and NLP extraction.
    """

    def __init__(self, config: ExtractionConfig | None = None) -> None:
        self.config = config or ExtractionConfig()
        self._transformers = TransformerService(self.config)
        self._extractor = ResumeExtractor(self._transformers, self.config)

    @classmethod
    def from_config_file(cls, path: Path | str) -> ResumeParser:
        config = ExtractionConfig.from_yaml(Path(path))
        return cls(config)

    def parse_file(self, path: Path | str) -> ParsedResume:
        """Load and parse a resume file (PDF, DOCX, or DOC)."""
        resolved = Path(path).resolve()
        logger.info("Parsing resume file: %s", resolved)

        try:
            raw_text = load_document(resolved)
        except ResumeParserError:
            raise
        except Exception as exc:
            raise ExtractionError(f"Unexpected error loading '{resolved}': {exc}") from exc

        return self.parse_text(raw_text, source=str(resolved))

    def parse_text(self, text: str, source: str = "text") -> ParsedResume:
        """Parse already-extracted resume plain text."""
        normalized = normalize_text(text)
        if not normalized:
            raise ExtractionError(f"No text available to parse from {source}")

        logger.info("Extracting structured fields from %s (%d chars)", source, len(normalized))
        try:
            return self._extractor.extract(normalized)
        except ResumeParserError:
            raise
        except Exception as exc:
            raise ExtractionError(f"Failed to extract resume fields from {source}: {exc}") from exc

    def parse_file_to_json(self, path: Path | str, *, indent: int = 2) -> str:
        result = self.parse_file(path)
        return json.dumps(result.to_json_dict(), indent=indent, ensure_ascii=False)

    def parse_text_to_dict(self, text: str) -> dict[str, Any]:
        return self.parse_text(text).to_json_dict()


def configure_logging(level: int = logging.INFO) -> None:
    """Configure application-wide logging."""
    from resume_parser.constants import LOG_FORMAT

    logging.basicConfig(level=level, format=LOG_FORMAT)

"""Resume parser package public API."""

from resume_parser.exceptions import (
    CorruptedDocumentError,
    DocumentLoadError,
    EmptyDocumentError,
    ExtractionError,
    ModelLoadError,
    ResumeParserError,
    UnsupportedFormatError,
)
from resume_parser.models import (
    CertificationEntry,
    ContactInfo,
    EducationEntry,
    ExperienceEntry,
    LanguageEntry,
    ParsedResume,
    ProjectEntry,
)
from resume_parser.parser import ResumeParser, configure_logging
from resume_parser.schemas import ExtractionConfig

__all__ = [
    "CertificationEntry",
    "ContactInfo",
    "CorruptedDocumentError",
    "DocumentLoadError",
    "EducationEntry",
    "EmptyDocumentError",
    "ExperienceEntry",
    "ExtractionConfig",
    "ExtractionError",
    "LanguageEntry",
    "ModelLoadError",
    "ParsedResume",
    "ProjectEntry",
    "ResumeParser",
    "ResumeParserError",
    "UnsupportedFormatError",
    "configure_logging",
]

__version__ = "1.0.0"

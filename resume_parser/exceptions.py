"""Custom exceptions for the resume parser."""

from __future__ import annotations


class ResumeParserError(Exception):
    """Base exception for resume parser failures."""


class UnsupportedFormatError(ResumeParserError):
    """Raised when a file format is not supported."""


class DocumentLoadError(ResumeParserError):
    """Raised when document text cannot be extracted."""


class EmptyDocumentError(DocumentLoadError):
    """Raised when a document contains no extractable text."""


class CorruptedDocumentError(DocumentLoadError):
    """Raised when a document appears corrupted or unreadable."""


class ModelLoadError(ResumeParserError):
    """Raised when an NLP model fails to load."""


class ExtractionError(ResumeParserError):
    """Raised when structured extraction fails unexpectedly."""

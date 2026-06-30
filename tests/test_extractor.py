"""Tests for structured field extraction."""

from unittest.mock import MagicMock

from resume_parser.extractor import ResumeExtractor
from resume_parser.schemas import EntityMatch, ExtractionConfig


def test_extract_contact_and_sections(sample_resume_text: str, mock_transformer_service: MagicMock):
    mock_transformer_service.extract_entities.return_value = [
        EntityMatch(text="Jane Doe", label="PER", start=0, end=8, confidence=0.92),
    ]
    extractor = ResumeExtractor(mock_transformer_service, ExtractionConfig(include_confidence=True))
    result = extractor.extract(sample_resume_text)

    assert result.contact.email == "jane.doe@email.com"
    assert result.contact.full_name == "Jane Doe"
    assert len(result.experience) >= 1
    assert len(result.education) >= 1
    assert "Python" in result.skills
    assert len(result.projects) >= 1
    assert len(result.certifications) >= 1
    assert len(result.languages) >= 1


def test_extract_returns_nulls_not_fake_values(sample_resume_text: str, mock_transformer_service: MagicMock):
    extractor = ResumeExtractor(mock_transformer_service, ExtractionConfig(include_confidence=False))
    result = extractor.extract(sample_resume_text)
    payload = result.to_json_dict()

    assert "contact" in payload
    # Missing optional nested values should serialize as null, not be omitted incorrectly
    for entry in payload["education"]:
        assert "institution" in entry

"""Tests for ResumeParser facade."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from resume_parser.exceptions import ExtractionError
from resume_parser.parser import ResumeParser


def test_parse_text(sample_resume_text: str):
    with patch("resume_parser.parser.TransformerService") as mock_service_cls:
        mock_service = MagicMock()
        mock_service.extract_entities.return_value = []
        mock_service.spacy_entities.return_value = []
        mock_service.classify_section.return_value = ("other", 0.1)
        mock_service.semantic_skill_filter.side_effect = lambda c, s: list(c)
        mock_service_cls.return_value = mock_service

        parser = ResumeParser()
        result = parser.parse_text(sample_resume_text)
        assert result.contact.email == "jane.doe@email.com"


def test_parse_empty_text_raises():
    parser = ResumeParser()
    with pytest.raises(ExtractionError):
        parser.parse_text("   ")


def test_parse_text_to_dict_keys(sample_resume_text: str):
    with patch("resume_parser.parser.TransformerService") as mock_service_cls:
        mock_service = MagicMock()
        mock_service.extract_entities.return_value = []
        mock_service.spacy_entities.return_value = []
        mock_service.classify_section.return_value = ("other", 0.1)
        mock_service.semantic_skill_filter.side_effect = lambda c, s: list(c)
        mock_service_cls.return_value = mock_service

        data = ResumeParser().parse_text_to_dict(sample_resume_text)
        assert set(data.keys()) == {
            "contact",
            "education",
            "experience",
            "skills",
            "projects",
            "certifications",
            "languages",
        }

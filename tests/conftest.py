"""Shared pytest fixtures."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from resume_parser.schemas import ExtractionConfig
from resume_parser.transformers import TransformerService

SAMPLE_RESUME_TEXT = """\
JANE DOE
Software Engineer
jane.doe@email.com | +1 (555) 123-4567
linkedin.com/in/janedoe | github.com/janedoe | https://janedoe.dev

SUMMARY
Backend engineer with 5+ years building NLP and document processing systems.

EXPERIENCE
Senior Software Engineer - Acme Corp
Jan 2021 - Present
- Designed transformer-based document extraction pipelines
- Led migration to microservices on AWS
- Mentored junior engineers

Software Engineer at Beta Labs | Jun 2018 - Dec 2020
- Built REST APIs in Python and FastAPI
- Implemented CI/CD with Docker and GitHub Actions

EDUCATION
Massachusetts Institute of Technology
Bachelor of Science in Computer Science, specialization in Artificial Intelligence
2014 - 2018

SKILLS
Python, FastAPI, PyTorch, HuggingFace Transformers, spaCy, Docker, AWS, SQL, Git

PROJECTS
Resume Parser Service
Built an internal resume parsing tool using transformer models and pdfplumber.
Technologies: Python, transformers, pydantic

CERTIFICATIONS
AWS Certified Solutions Architect - Amazon Web Services, 2022
Professional Scrum Master I - Scrum.org, 2020

LANGUAGES
English (Native), Spanish (Professional), French (Basic)
"""


@pytest.fixture
def sample_resume_text() -> str:
    return SAMPLE_RESUME_TEXT


@pytest.fixture
def extraction_config() -> ExtractionConfig:
    return ExtractionConfig(include_confidence=True)


@pytest.fixture
def mock_transformer_service() -> MagicMock:
    service = MagicMock(spec=TransformerService)
    service.extract_entities.return_value = []
    service.spacy_entities.return_value = []
    service.classify_section.return_value = ("other", 0.1)
    service.semantic_skill_filter.side_effect = lambda candidates, seeds: list(candidates)
    return service

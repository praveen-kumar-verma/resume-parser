"""Shared constants for resume parsing."""

from __future__ import annotations

from pathlib import Path

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".docx", ".doc", ".txt"})

# HuggingFace model identifiers
NER_MODEL_NAME = "dslim/bert-base-NER"
ZERO_SHOT_MODEL_NAME = "typeform/distilbert-base-uncased-mnli"
SENTENCE_TRANSFORMER_MODEL_NAME = "all-MiniLM-L6-v2"

# Section labels used by zero-shot classification
RESUME_SECTION_LABELS: tuple[str, ...] = (
    "contact information",
    "work experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "languages",
    "summary or objective",
    "other",
)

# Header keywords for heuristic section detection (case-insensitive)
SECTION_HEADER_KEYWORDS: dict[str, tuple[str, ...]] = {
    "experience": (
        "experience",
        "employment",
        "work history",
        "professional experience",
        "work experience",
        "career history",
    ),
    "education": (
        "education",
        "academic",
        "qualifications",
        "educational background",
    ),
    "skills": (
        "skills",
        "technical skills",
        "core competencies",
        "technologies",
        "expertise",
    ),
    "projects": (
        "projects",
        "personal projects",
        "key projects",
        "portfolio projects",
    ),
    "certifications": (
        "certifications",
        "certificates",
        "licenses",
        "credentials",
    ),
    "languages": (
        "languages",
        "language proficiency",
    ),
}

# Skill deduplication threshold (0-100)
SKILL_FUZZY_DEDUP_THRESHOLD = 88

# Minimum confidence to accept a zero-shot section label
SECTION_CLASSIFICATION_THRESHOLD = 0.35

# Maximum characters sent to transformer models per batch
MAX_CHUNK_CHARS = 512

# Default spaCy model
SPACY_MODEL_NAME = "en_core_web_sm"

# Logging format
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

DEFAULT_CONFIG_PATH = Path("config") / "extraction_rules.yaml"

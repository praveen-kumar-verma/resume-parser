"""Configuration and internal schemas for extraction."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from resume_parser.constants import (
    NER_MODEL_NAME,
    SECTION_CLASSIFICATION_THRESHOLD,
    SENTENCE_TRANSFORMER_MODEL_NAME,
    SKILL_FUZZY_DEDUP_THRESHOLD,
    SPACY_MODEL_NAME,
    ZERO_SHOT_MODEL_NAME,
)


@dataclass
class ExtractionConfig:
    """Runtime configuration for the extraction pipeline."""

    ner_model_name: str = NER_MODEL_NAME
    zero_shot_model_name: str = ZERO_SHOT_MODEL_NAME
    sentence_transformer_model_name: str = SENTENCE_TRANSFORMER_MODEL_NAME
    spacy_model_name: str = SPACY_MODEL_NAME
    section_classification_threshold: float = SECTION_CLASSIFICATION_THRESHOLD
    skill_fuzzy_dedup_threshold: int = SKILL_FUZZY_DEDUP_THRESHOLD
    include_confidence: bool = True
    use_gpu: bool = False
    extra_section_keywords: dict[str, tuple[str, ...]] = field(default_factory=dict)
    skill_seed_terms: tuple[str, ...] = field(default_factory=tuple)

    @classmethod
    def from_yaml(cls, path: Path) -> ExtractionConfig:
        """Load configuration from a YAML file."""
        if not path.exists():
            return cls()

        with path.open(encoding="utf-8") as handle:
            raw: dict[str, Any] = yaml.safe_load(handle) or {}

        extra_keywords = {
            key: tuple(values)
            for key, values in (raw.get("extra_section_keywords") or {}).items()
        }
        skill_seeds = tuple(raw.get("skill_seed_terms") or ())

        return cls(
            ner_model_name=raw.get("ner_model_name", NER_MODEL_NAME),
            zero_shot_model_name=raw.get("zero_shot_model_name", ZERO_SHOT_MODEL_NAME),
            sentence_transformer_model_name=raw.get(
                "sentence_transformer_model_name",
                SENTENCE_TRANSFORMER_MODEL_NAME,
            ),
            spacy_model_name=raw.get("spacy_model_name", SPACY_MODEL_NAME),
            section_classification_threshold=float(
                raw.get("section_classification_threshold", SECTION_CLASSIFICATION_THRESHOLD)
            ),
            skill_fuzzy_dedup_threshold=int(
                raw.get("skill_fuzzy_dedup_threshold", SKILL_FUZZY_DEDUP_THRESHOLD)
            ),
            include_confidence=bool(raw.get("include_confidence", True)),
            use_gpu=bool(raw.get("use_gpu", False)),
            extra_section_keywords=extra_keywords,
            skill_seed_terms=skill_seeds,
        )


@dataclass
class TextBlock:
    """A contiguous block of resume text with optional metadata."""

    text: str
    line_start: int
    line_end: int
    section: str | None = None
    confidence: float | None = None


@dataclass
class EntityMatch:
    """An entity extracted by NLP with optional confidence."""

    text: str
    label: str
    start: int
    end: int
    confidence: float | None = None

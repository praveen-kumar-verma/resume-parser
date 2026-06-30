"""HuggingFace transformer and spaCy model wrappers."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Sequence

import spacy
import torch
from transformers import pipeline

from resume_parser.constants import (
    MAX_CHUNK_CHARS,
    NER_MODEL_NAME,
    RESUME_SECTION_LABELS,
    SENTENCE_TRANSFORMER_MODEL_NAME,
    ZERO_SHOT_MODEL_NAME,
)
from resume_parser.exceptions import ModelLoadError
from resume_parser.schemas import EntityMatch, ExtractionConfig

logger = logging.getLogger(__name__)


class TransformerService:
    """Lazy-loaded NLP models for resume entity and section extraction."""

    def __init__(self, config: ExtractionConfig | None = None) -> None:
        self.config = config or ExtractionConfig()
        self._device = 0 if self.config.use_gpu and torch.cuda.is_available() else -1
        self._ner_pipeline = None
        self._zero_shot_pipeline = None
        self._sentence_model = None
        self._spacy_nlp = None

    @property
    def ner_pipeline(self):
        if self._ner_pipeline is None:
            try:
                self._ner_pipeline = pipeline(
                    "ner",
                    model=self.config.ner_model_name,
                    aggregation_strategy="simple",
                    device=self._device,
                )
            except Exception as exc:
                raise ModelLoadError(
                    f"Failed to load NER model '{self.config.ner_model_name}': {exc}"
                ) from exc
        return self._ner_pipeline

    @property
    def zero_shot_pipeline(self):
        if self._zero_shot_pipeline is None:
            try:
                self._zero_shot_pipeline = pipeline(
                    "zero-shot-classification",
                    model=self.config.zero_shot_model_name,
                    device=self._device,
                )
            except Exception as exc:
                raise ModelLoadError(
                    f"Failed to load zero-shot model '{self.config.zero_shot_model_name}': {exc}"
                ) from exc
        return self._zero_shot_pipeline

    @property
    def sentence_model(self):
        if self._sentence_model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._sentence_model = SentenceTransformer(
                    self.config.sentence_transformer_model_name
                )
            except Exception as exc:
                raise ModelLoadError(
                    "Failed to load sentence-transformer model "
                    f"'{self.config.sentence_transformer_model_name}': {exc}"
                ) from exc
        return self._sentence_model

    @property
    def spacy_nlp(self):
        if self._spacy_nlp is None:
            try:
                self._spacy_nlp = spacy.load(self.config.spacy_model_name)
            except OSError as exc:
                raise ModelLoadError(
                    f"spaCy model '{self.config.spacy_model_name}' is not installed. "
                    "Run: python -m spacy download en_core_web_sm"
                ) from exc
        return self._spacy_nlp

    def extract_entities(self, text: str) -> list[EntityMatch]:
        """Run token-classification NER over text chunks."""
        if not text.strip():
            return []

        entities: list[EntityMatch] = []
        offset = 0
        for chunk in _chunk_with_offset(text, MAX_CHUNK_CHARS):
            chunk_text, chunk_offset = chunk
            try:
                raw_entities = self.ner_pipeline(chunk_text)
            except Exception as exc:
                logger.warning("NER inference failed for chunk: %s", exc)
                continue

            for item in raw_entities:
                entities.append(
                    EntityMatch(
                        text=item.get("word", "").replace("##", ""),
                        label=item.get("entity_group", item.get("entity", "MISC")),
                        start=int(item.get("start", 0)) + chunk_offset,
                        end=int(item.get("end", 0)) + chunk_offset,
                        confidence=float(item.get("score", 0.0)),
                    )
                )
            offset += len(chunk_text)

        return _merge_overlapping_entities(entities)

    def classify_section(self, text: str) -> tuple[str, float]:
        """Classify a text block into a resume section label."""
        snippet = text.strip()[:MAX_CHUNK_CHARS]
        if not snippet:
            return "other", 0.0

        try:
            result = self.zero_shot_pipeline(
                snippet,
                candidate_labels=list(RESUME_SECTION_LABELS),
                multi_label=False,
            )
        except Exception as exc:
            logger.warning("Zero-shot classification failed: %s", exc)
            return "other", 0.0

        label = result["labels"][0]
        score = float(result["scores"][0])
        return label, score

    def spacy_entities(self, text: str) -> list[EntityMatch]:
        """Extract entities using spaCy for supplementary signals."""
        doc = self.spacy_nlp(text[:100_000])
        return [
            EntityMatch(
                text=ent.text,
                label=ent.label_,
                start=ent.start_char,
                end=ent.end_char,
                confidence=None,
            )
            for ent in doc.ents
        ]

    def semantic_skill_filter(self, candidates: Sequence[str], seeds: Sequence[str]) -> list[str]:
        """
        Rank skill candidates against seed terms using sentence embeddings.

        Candidates with low similarity to any known skill/domain term are deprioritized.
        """
        if not candidates:
            return []
        if not seeds:
            return list(candidates)

        model = self.sentence_model
        seed_embeddings = model.encode(list(seeds), convert_to_tensor=True)
        candidate_embeddings = model.encode(list(candidates), convert_to_tensor=True)

        from sentence_transformers import util

        similarities = util.cos_sim(candidate_embeddings, seed_embeddings)
        max_scores = similarities.max(dim=1).values.tolist()

        filtered: list[str] = []
        for candidate, score in zip(candidates, max_scores):
            # Keep if similar to a seed term OR looks like a standalone technical token
            if score >= 0.25 or _is_likely_technical_token(candidate):
                filtered.append(candidate)
        return filtered


def _chunk_with_offset(text: str, max_chars: int) -> list[tuple[str, int]]:
    if len(text) <= max_chars:
        return [(text, 0)]

    chunks: list[tuple[str, int]] = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary
        chunks.append((text[start:end], start))
        start = end
    return chunks


def _merge_overlapping_entities(entities: list[EntityMatch]) -> list[EntityMatch]:
    if not entities:
        return []

    sorted_entities = sorted(entities, key=lambda e: (e.start, -e.end))
    merged: list[EntityMatch] = [sorted_entities[0]]

    for current in sorted_entities[1:]:
        previous = merged[-1]
        if current.start <= previous.end and current.label == previous.label:
            merged[-1] = EntityMatch(
                text=f"{previous.text} {current.text}".strip(),
                label=previous.label,
                start=previous.start,
                end=max(previous.end, current.end),
                confidence=max(
                    previous.confidence or 0.0,
                    current.confidence or 0.0,
                ),
            )
        else:
            merged.append(current)
    return merged


def _is_likely_technical_token(token: str) -> bool:
    lower = token.lower()
    if any(char.isdigit() for char in token):
        return True
    if lower.endswith(("js", "py", "net", "sql")):
        return True
    if token.isupper() and len(token) <= 6:
        return True
    return False


@lru_cache(maxsize=2)
def get_transformer_service(
    config_json: str | None = None,
) -> TransformerService:
    """Cached factory for testability and reuse."""
    if config_json:
        import json

        data = json.loads(config_json)
        config = ExtractionConfig(**data)
    else:
        config = ExtractionConfig()
    return TransformerService(config)

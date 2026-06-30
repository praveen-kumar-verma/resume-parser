"""Resume text preprocessing pipeline."""

from __future__ import annotations

import re

from resume_parser.utils import normalize_text, split_lines


def preprocess_resume_text(raw_text: str) -> str:
    """
    Run normalization and light structural cleanup before extraction.

    Removes page numbers, collapses hyphenated line breaks, and trims noise lines.
    """
    text = normalize_text(raw_text)
    text = _remove_page_numbers(text)
    text = _fix_hyphenated_line_breaks(text)
    text = _remove_noise_lines(text)
    return text.strip()


def _remove_page_numbers(text: str) -> str:
    return re.sub(r"(?m)^\s*page\s+\d+\s+of\s+\d+\s*$", "", text, flags=re.IGNORECASE)


def _fix_hyphenated_line_breaks(text: str) -> str:
    return re.sub(r"(\w)-\n(\w)", r"\1\2", text)


def _remove_noise_lines(text: str) -> str:
    lines = split_lines(text)
    cleaned: list[str] = []
    for line in lines:
        if re.fullmatch(r"[-_=]{3,}", line):
            continue
        cleaned.append(line)
    return "\n".join(cleaned)

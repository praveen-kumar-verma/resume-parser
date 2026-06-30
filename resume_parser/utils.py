"""Text normalization and lightweight extraction helpers."""

from __future__ import annotations

import logging
import re
import unicodedata
from typing import Iterable

from rapidfuzz import fuzz

from resume_parser.constants import SKILL_FUZZY_DEDUP_THRESHOLD

logger = logging.getLogger(__name__)

EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    re.IGNORECASE,
)
PHONE_PATTERN = re.compile(
    r"(?:\+?\d{1,3}[\s.-]?)?"
    r"(?:\(?\d{3}\)?[\s.-]?)?"
    r"\d{3}[\s.-]?\d{4}"
    r"(?:\s*(?:ext|x)\.?\s*\d{1,5})?",
    re.IGNORECASE,
)
LINKEDIN_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-_%]+/?",
    re.IGNORECASE,
)
GITHUB_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+/?",
    re.IGNORECASE,
)
PORTFOLIO_PATTERN = re.compile(
    r"https?://(?:www\.)?[\w\-]+(?:\.[\w\-]+)+[\w\-./?%&=]*",
    re.IGNORECASE,
)
YEAR_PATTERN = re.compile(r"\b(19|20)\d{2}\b")
DATE_RANGE_PATTERN = re.compile(
    r"(?P<start>"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}"
    r"|\d{1,2}/\d{4}"
    r"|\d{4}"
    r")"
    r"\s*(?:-|–|—|to)\s*"
    r"(?P<end>"
    r"Present|Current"
    r"|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}"
    r"|\d{1,2}/\d{4}"
    r"|\d{4}"
    r")",
    re.IGNORECASE,
)
DEGREE_PATTERN = re.compile(
    r"\b("
    r"B\.?\s*Tech|B\.?\s*E\.?|B\.?\s*Sc|Bachelor(?:'s)?|"
    r"M\.?\s*Tech|M\.?\s*E\.?|M\.?\s*Sc|Master(?:'s)?|"
    r"Ph\.?\s*D|Doctorate|MBA|BBA|BCA|MCA|Diploma|Associate"
    r")\b",
    re.IGNORECASE,
)
BULLET_PREFIX = re.compile(r"^[\u2022\u2023\u25E6\u2043\u2219\-\*\•]\s*")


def normalize_text(text: str) -> str:
    """Normalize unicode, whitespace, and common resume artifacts."""
    if not text:
        return ""

    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def split_lines(text: str) -> list[str]:
    """Split text into non-empty trimmed lines."""
    return [line.strip() for line in text.splitlines() if line.strip()]


def extract_email(text: str) -> str | None:
    match = EMAIL_PATTERN.search(text)
    return match.group(0) if match else None


def extract_phone(text: str) -> str | None:
    candidates = PHONE_PATTERN.findall(text)
    for candidate in candidates:
        digits = re.sub(r"\D", "", candidate)
        if 10 <= len(digits) <= 15:
            return candidate.strip()
    return None


def extract_linkedin(text: str) -> str | None:
    match = LINKEDIN_PATTERN.search(text)
    return match.group(0) if match else None


def extract_github(text: str) -> str | None:
    match = GITHUB_PATTERN.search(text)
    return match.group(0) if match else None


def extract_portfolio(text: str) -> str | None:
    for match in PORTFOLIO_PATTERN.finditer(text):
        url = match.group(0)
        lower = url.lower()
        if "linkedin.com" in lower or "github.com" in lower:
            continue
        return url
    return None


def extract_years(text: str) -> list[str]:
    return [match.group(0) for match in YEAR_PATTERN.finditer(text)]


def extract_date_range(text: str) -> tuple[str | None, str | None, str | None]:
    """Return (start_date, end_date, duration_string)."""
    match = DATE_RANGE_PATTERN.search(text)
    if not match:
        return None, None, None
    return match.group("start"), match.group("end"), match.group(0)


def strip_bullet(line: str) -> str:
    return BULLET_PREFIX.sub("", line).strip()


def is_section_header(line: str) -> bool:
    """Heuristic: short uppercase or title-case line ending without punctuation."""
    cleaned = re.sub(r"[^a-zA-Z\s]", "", line).strip()
    if not cleaned or len(cleaned) > 60:
        return False
    words = cleaned.split()
    if len(words) > 6:
        return False
    alpha_chars = [c for c in line if c.isalpha()]
    if not alpha_chars:
        return False
    upper_ratio = sum(c.isupper() for c in alpha_chars) / len(alpha_chars)
    return upper_ratio > 0.6 or line.isupper()


def deduplicate_skills(
    skills: Iterable[str],
    threshold: int = SKILL_FUZZY_DEDUP_THRESHOLD,
) -> list[str]:
    """Remove near-duplicate skills using fuzzy matching."""
    unique: list[str] = []
    for skill in skills:
        cleaned = skill.strip()
        if not cleaned or len(cleaned) < 2:
            continue
        if any(fuzz.ratio(cleaned.lower(), existing.lower()) >= threshold for existing in unique):
            continue
        unique.append(cleaned)
    return unique


def chunk_text(text: str, max_chars: int = 512) -> list[str]:
    """Split long text into model-friendly chunks on sentence boundaries."""
    if len(text) <= max_chars:
        return [text]

    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        candidate = f"{current} {sentence}".strip() if current else sentence
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = sentence[:max_chars]
    if current:
        chunks.append(current)
    return chunks


def looks_like_skill_token(token: str) -> bool:
    """Filter obvious non-skill tokens from comma-separated lists."""
    lower = token.lower().strip()
    if not lower or len(lower) < 2:
        return False
    if lower in {"and", "or", "etc", "including", "with"}:
        return False
    if EMAIL_PATTERN.search(token) or PHONE_PATTERN.search(token):
        return False
    return True

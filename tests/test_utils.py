"""Tests for utility helpers."""

from resume_parser.utils import (
    deduplicate_skills,
    extract_email,
    extract_github,
    extract_linkedin,
    extract_phone,
    normalize_text,
)


def test_extract_email():
    assert extract_email("Contact: jane.doe@email.com today") == "jane.doe@email.com"


def test_extract_phone():
    assert extract_phone("Call +1 (555) 123-4567") is not None


def test_extract_linkedin():
    url = extract_linkedin("Profile: linkedin.com/in/janedoe")
    assert url is not None
    assert "linkedin.com" in url


def test_extract_github():
    url = extract_github("Code: github.com/janedoe")
    assert url is not None
    assert "github.com" in url


def test_normalize_text_collapses_whitespace():
    assert normalize_text("Hello   world\n\n\nTest") == "Hello world\n\nTest"


def test_deduplicate_skills_fuzzy():
    skills = ["Python", "python", "PyTorch", "Java"]
    result = deduplicate_skills(skills, threshold=90)
    assert "Python" in result
    assert "python" not in result[1:]  # duplicate removed
    assert "Java" in result

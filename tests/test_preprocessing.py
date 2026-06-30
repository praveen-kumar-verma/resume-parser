"""Tests for preprocessing pipeline."""

from resume_parser.preprocessing import preprocess_resume_text


def test_preprocess_removes_page_numbers():
    raw = "Experience\nBuilt APIs\nPage 2 of 3\nMore text"
    result = preprocess_resume_text(raw)
    assert "Page 2 of 3" not in result
    assert "Built APIs" in result


def test_preprocess_fixes_hyphenated_breaks():
    raw = "docu-\nment processing"
    result = preprocess_resume_text(raw)
    assert "document processing" in result

"""Tests for the web upload API."""

from io import BytesIO
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from resume_parser.exceptions import UnsupportedFormatError
from resume_parser.models import ContactInfo, ParsedResume
from web.app import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def mock_parser() -> MagicMock:
    parser = MagicMock()
    parser.parse_file.return_value = ParsedResume(
        contact=ContactInfo(full_name="Jane Doe", email="jane@example.com"),
    )
    return parser


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_index_page(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Resume Parser" in response.text


def test_parse_upload_success(client: TestClient, mock_parser: MagicMock) -> None:
    with patch("web.app.get_parser", return_value=mock_parser):
        response = client.post(
            "/api/parse",
            files={"file": ("resume.txt", b"Jane Doe\njane@example.com", "text/plain")},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["contact"]["email"] == "jane@example.com"
    assert payload["_meta"]["download_name"] == "resume_parsed.json"


def test_parse_unsupported_format(client: TestClient) -> None:
    response = client.post(
        "/api/parse",
        files={"file": ("resume.rtf", b"content", "application/rtf")},
    )
    assert response.status_code == 400
    assert "Unsupported" in response.json()["detail"]


def test_parse_empty_file(client: TestClient) -> None:
    response = client.post(
        "/api/parse",
        files={"file": ("resume.txt", b"", "text/plain")},
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_parse_resume_error(client: TestClient, mock_parser: MagicMock) -> None:
    mock_parser.parse_file.side_effect = UnsupportedFormatError("bad file")
    with patch("web.app.get_parser", return_value=mock_parser):
        response = client.post(
            "/api/parse",
            files={"file": ("resume.pdf", b"%PDF", "application/pdf")},
        )

    assert response.status_code == 422
    assert "bad file" in response.json()["detail"]

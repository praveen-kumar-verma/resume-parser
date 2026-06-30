"""FastAPI web application for resume upload and JSON download."""

from __future__ import annotations

import json
import logging
import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from resume_parser import ResumeParser, configure_logging
from resume_parser.constants import SUPPORTED_EXTENSIONS
from resume_parser.exceptions import ResumeParserError

configure_logging()
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEFAULT_CONFIG = Path(__file__).resolve().parent.parent / "config" / "extraction_rules.yaml"

app = FastAPI(
    title="Resume Parser",
    description="Upload a resume and download structured JSON output.",
    version="1.0.0",
)

_parser: ResumeParser | None = None


def get_parser() -> ResumeParser:
    """Lazy singleton so models load once per server process."""
    global _parser
    if _parser is None:
        if DEFAULT_CONFIG.exists():
            _parser = ResumeParser.from_config_file(DEFAULT_CONFIG)
        else:
            _parser = ResumeParser()
        logger.info("Resume parser initialized")
    return _parser


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/parse")
async def parse_resume(file: UploadFile = File(...)) -> dict[str, Any]:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected.")

    extension = Path(file.filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{extension}'. Supported: {supported}",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    suffix = extension or ".bin"
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
            handle.write(content)
            temp_path = Path(handle.name)

        result = get_parser().parse_file(temp_path)
        payload = result.to_json_dict()
        payload["_meta"] = {
            "filename": file.filename,
            "download_name": f"{Path(file.filename).stem}_parsed.json",
        }
        return payload
    except ResumeParserError as exc:
        logger.warning("Parse failed for %s: %s", file.filename, exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected parse failure for %s", file.filename)
        raise HTTPException(status_code=500, detail="Failed to parse resume.") from exc
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("web.app:app", host="127.0.0.1", port=8000, reload=False)

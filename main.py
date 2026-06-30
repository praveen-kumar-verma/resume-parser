"""CLI entry point for the resume parser."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from resume_parser import ResumeParser, configure_logging
from resume_parser.exceptions import ResumeParserError
from resume_parser.schemas import ExtractionConfig


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Parse PDF, DOCX, and DOC resumes into structured JSON.",
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Path to a resume file (.pdf, .docx, .doc, .txt)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Write JSON output to this file instead of stdout",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Optional YAML configuration file for extraction rules",
    )
    parser.add_argument(
        "--no-confidence",
        action="store_true",
        help="Omit confidence scores from output",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    configure_logging(logging.DEBUG if args.verbose else logging.INFO)

    try:
        if args.config:
            resume_parser = ResumeParser.from_config_file(args.config)
        else:
            config = ExtractionConfig(include_confidence=not args.no_confidence)
            resume_parser = ResumeParser(config)

        result = resume_parser.parse_file(args.input)
        payload = json.dumps(result.to_json_dict(), indent=2, ensure_ascii=False)

        if args.output:
            args.output.write_text(payload, encoding="utf-8")
            logging.getLogger(__name__).info("Wrote output to %s", args.output)
        else:
            print(payload)
        return 0

    except ResumeParserError as exc:
        logging.getLogger(__name__).error("%s", exc)
        return 1
    except KeyboardInterrupt:
        logging.getLogger(__name__).warning("Interrupted")
        return 130


if __name__ == "__main__":
    sys.exit(main())

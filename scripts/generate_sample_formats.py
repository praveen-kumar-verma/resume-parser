"""Optional utility to generate sample resume files for local testing."""

from __future__ import annotations

from pathlib import Path

from docx import Document

from tests.conftest import SAMPLE_RESUME_TEXT


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    sample_dir = root / "sample_data"
    sample_dir.mkdir(exist_ok=True)

    sample_txt = sample_dir / "sample_resume.txt"
    sample_docx = sample_dir / "sample_resume.docx"
    sample_pdf = sample_dir / "sample_resume.pdf"

    sample_txt.write_text(SAMPLE_RESUME_TEXT, encoding="utf-8")
    print(f"Created {sample_txt}")

    document = Document()
    for line in SAMPLE_RESUME_TEXT.splitlines():
        document.add_paragraph(line)
    document.save(sample_docx)
    print(f"Created {sample_docx}")

    _write_pdf(sample_pdf, SAMPLE_RESUME_TEXT)
    print(f"Created {sample_pdf}")


def _write_pdf(path: Path, text: str) -> None:
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise SystemExit(
            "fpdf2 is required to generate sample PDF. Install with: pip install fpdf2"
        ) from exc

    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Helvetica", size=10)
    for line in text.splitlines():
        safe_line = line.encode("latin-1", errors="replace").decode("latin-1").strip()
        if not safe_line:
            pdf.ln(5)
            continue
        pdf.multi_cell(pdf.epw, 5, safe_line)
    pdf.output(str(path))


if __name__ == "__main__":
    main()

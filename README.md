# Resume Parser

A production-oriented Python service that extracts structured information from resumes in **PDF**, **DOCX**, and **DOC** formats. The parser combines document loaders, a preprocessing pipeline, and NLP models (HuggingFace Transformers, spaCy, sentence-transformers) to return clean JSON suitable for downstream HR systems, ATS integrations, or internal tooling.

## Project Overview

This tool reads unstructured resume documents and produces a normalized JSON payload with:

- Contact information (name, email, phone, LinkedIn, GitHub, portfolio)
- Education history
- Work experience with responsibilities
- Skills (deduplicated)
- Projects, certifications, and languages when present

Regex is used only for highly structured entities (email, phone, URLs). Semantic extraction and section understanding rely on transformer models and spaCy.

## Quick Start

```bash
git clone <repository-url>
cd <project-folder>

python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
python -m pip install "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"

python -m uvicorn web.app:app --reload --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000), upload a resume, and download the parsed JSON.

> Replace `<repository-url>` and `<project-folder>` with your clone URL and the directory name created by `git clone`.

## Architecture

```
main.py                  # CLI entry point
web/                     # FastAPI upload UI
├── app.py
└── static/
resume_parser/
├── parser.py            # Facade: load document → extract → return model
├── document_loader.py   # PDF / DOCX / DOC loaders behind common interface
├── preprocessing.py     # Text normalization and cleanup
├── extractor.py         # Section partitioning and field extraction
├── transformers.py      # HuggingFace + spaCy model wrappers
├── models.py            # Pydantic output schema
├── schemas.py           # Config and internal dataclasses
├── constants.py         # Model names, thresholds, keywords
├── utils.py             # Regex helpers, deduplication, chunking
└── exceptions.py        # Typed error hierarchy
```

### Processing Flow

1. **Document loading** — format-specific loader extracts raw text.
2. **Preprocessing** — unicode normalization, noise removal, line-break fixes.
3. **Section partitioning** — header heuristics + zero-shot classification.
4. **Entity extraction** — BERT NER + spaCy for persons, organizations, dates.
5. **Field parsing** — section-specific logic for education, experience, skills, etc.
6. **Post-processing** — fuzzy skill deduplication, semantic skill filtering.

```mermaid
flowchart LR
    A[Resume File] --> B[Document Loader]
    B --> C[Preprocessing]
    C --> D[Section Partitioner]
    D --> E[NLP Models]
    E --> F[Field Extractors]
    F --> G[JSON Output]
```

## Setup

### Prerequisites

- Python 3.10+
- pip
- Git (to clone the repository)

**Optional (for legacy `.doc` files):**

- [antiword](http://www.winfield.demon.nl/) — lightweight DOC text extraction
- [LibreOffice](https://www.libreoffice.org/) — headless conversion fallback
- textract system dependencies (see [textract docs](https://github.com/deanmalmgren/textract))

### Installation

Clone the repository and move into the project root (the folder name depends on how you cloned it):

```bash
git clone <repository-url>
cd <project-folder>
```

**Option A — automated setup (recommended on Windows):**

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
.\.venv\Scripts\Activate.ps1
```

**Option B — manual setup:**

```bash
python -m venv .venv
```

```powershell
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pip install "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"
```

On some environments this works instead of the wheel URL:

```bash
python -m spacy download en_core_web_sm
```

> **Windows tip:** If `python` is not found, use `py -3` instead (e.g. `py -3 -m venv .venv`).

> **Note:** First parse downloads HuggingFace models (`dslim/bert-base-NER`, `typeform/distilbert-base-uncased-mnli`, `all-MiniLM-L6-v2`). Ensure network access and ~1–2 GB disk space. No `.env` file or Hugging Face token is required for public models.

### Verify installation

Run these from the project root with the virtual environment activated:

```bash
python -c "import spacy; spacy.load('en_core_web_sm'); print('spaCy OK')"
pytest tests/ -v
```

**Windows — verify all documented steps:**

```powershell
powershell -ExecutionPolicy Bypass -File scripts/verify_readme_steps.ps1
```

## Dependencies

| Package | Purpose |
|---------|---------|
| `transformers`, `torch` | NER and zero-shot section classification |
| `sentence-transformers` | Semantic skill validation |
| `spacy` | Supplementary NER and linguistic features |
| `pdfplumber` | PDF text extraction |
| `python-docx`, `docx2txt` | DOCX parsing |
| `textract` | Optional DOC backend |
| `pydantic` | Output schema validation |
| `rapidfuzz` | Fuzzy skill deduplication |
| `PyYAML` | Configurable extraction rules |
| `fastapi`, `uvicorn` | Web UI for upload and JSON download |

## Usage

### Web UI (recommended)

From the project root:

```bash
python -m uvicorn web.app:app --reload --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

1. Upload a resume (PDF, DOCX, DOC, or TXT)
2. Click **Parse Resume**
3. Preview the JSON output
4. Click **Download JSON** after a successful parse

> The first parse may take a minute while models load into memory.

### CLI

Parse any resume file on your machine:

```bash
python main.py path/to/resume.pdf -o output.json
python main.py path/to/resume.docx -o output.json
python main.py path/to/resume.doc -o output.json
```

With custom configuration and verbose logging:

```bash
python main.py path/to/resume.pdf --config config/extraction_rules.yaml --verbose -o output.json
```

Omit `-o` to print JSON to the terminal. Use `--no-confidence` to exclude confidence scores.

### Python API

```python
from resume_parser import ResumeParser, configure_logging

configure_logging()

parser = ResumeParser()
result = parser.parse_file("path/to/resume.docx")

print(result.contact.email)
print(result.skills)

# Full JSON dict (missing values are null)
data = result.to_json_dict()
```

Load custom rules:

```python
from resume_parser import ResumeParser

parser = ResumeParser.from_config_file("config/extraction_rules.yaml")
parsed = parser.parse_file("path/to/resume.pdf")
```

## Optional Local Sample Files

The repository does not ship with sample resumes. To generate optional test files under `sample_data/`:

```bash
pip install fpdf2
python scripts/generate_sample_formats.py
```

This creates `sample_data/sample_resume.txt`, `.docx`, and `.pdf` for local CLI testing.

## Sample Output

```json
{
  "contact": {
    "full_name": "Jane Doe",
    "email": "jane.doe@email.com",
    "phone": "+1 (555) 123-4567",
    "linkedin": "linkedin.com/in/janedoe",
    "github": "github.com/janedoe",
    "portfolio": "https://janedoe.dev",
    "confidence": {
      "email": 0.99,
      "phone": 0.95,
      "linkedin": 0.98,
      "github": 0.98,
      "portfolio": 0.85,
      "full_name": 0.75
    }
  },
  "education": [
    {
      "institution": "Massachusetts Institute of Technology",
      "degree": "Bachelor of Science",
      "specialization": "Computer Science, specialization in Artificial Intelligence",
      "graduation_year": "2018",
      "duration": "2014 - 2018",
      "confidence": 0.7
    }
  ],
  "experience": [
    {
      "company": "Acme Corp",
      "designation": "Senior Software Engineer",
      "duration": "Jan 2021 - Present",
      "start_date": "Jan 2021",
      "end_date": "Present",
      "responsibilities": [
        "Designed transformer-based document extraction pipelines",
        "Led migration to microservices on AWS"
      ],
      "confidence": 0.72
    }
  ],
  "skills": ["Python", "FastAPI", "PyTorch", "Docker", "AWS", "SQL"],
  "projects": [
    {
      "title": "Resume Parser Service",
      "description": "Built an internal resume parsing tool using transformer models and pdfplumber.",
      "technologies": ["Python", "transformers", "pydantic"],
      "confidence": 0.65
    }
  ],
  "certifications": [
    {
      "certification_name": "AWS Certified Solutions Architect",
      "organization": "Amazon Web Services",
      "year": "2022",
      "confidence": 0.6
    }
  ],
  "languages": [
    {
      "language": "English",
      "proficiency": "Native",
      "confidence": 0.55
    }
  ]
}
```

## Error Handling

The parser raises typed exceptions for operational clarity:

| Exception | When |
|-----------|------|
| `UnsupportedFormatError` | File extension not in `.pdf`, `.docx`, `.doc`, `.txt` |
| `EmptyDocumentError` | File is empty or has no extractable text |
| `CorruptedDocumentError` | PDF/DOCX cannot be opened |
| `DocumentLoadError` | DOC conversion failed across all backends |
| `ModelLoadError` | NLP model or spaCy language pack missing |
| `ExtractionError` | Unexpected failure during field extraction |

All errors are logged with context. The CLI exits with code `1` on failure.

## Limitations

- **Scanned PDFs** without OCR yield empty text; integrate Tesseract separately if needed.
- **Complex layouts** (multi-column, tables) may merge sections incorrectly.
- **Legacy `.doc`** quality depends on installed converters; OLE fallback is best-effort.
- **Name extraction** can be ambiguous on resumes without clear headers.
- **First model load** is slow; models are cached in memory for subsequent parses.

## Future Improvements

- OCR pipeline for image-based PDFs (Tesseract / AWS Textract)
- Layout-aware PDF parsing (e.g., `unstructured`, `layoutparser`)
- Fine-tuned resume NER model on annotated corpora
- Async batch processing API (FastAPI + job queue)
- Model warm-up endpoint and ONNX quantization for faster inference
- Per-field confidence calibration on labeled evaluation set
- Support for RTF and HTML resume formats

## Testing

From the project root:

```bash
pytest tests/ -v
```

Tests mock transformer inference where possible so the suite runs without downloading large models. Document loader tests use lightweight fixtures.

## License

Internal use / assignment project.

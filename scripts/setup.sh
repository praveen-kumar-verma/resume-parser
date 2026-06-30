#!/usr/bin/env bash
# Resume Parser - setup script (matches README steps)
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Creating virtual environment..."
python3 -m venv .venv

echo "==> Installing Python dependencies..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

echo "==> Installing spaCy English model..."
.venv/bin/python -m pip install \
  "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"

echo "==> Verifying spaCy model..."
.venv/bin/python -c "import spacy; spacy.load('en_core_web_sm'); print('spaCy model OK')"

echo ""
echo "Setup complete. Activate the venv and run:"
echo "  source .venv/bin/activate"
echo "  python -m uvicorn web.app:app --reload --host 127.0.0.1 --port 8000"
echo ""
echo "Optional: python scripts/generate_sample_formats.py"

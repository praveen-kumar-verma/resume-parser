# Resume Parser - Windows setup script (matches README steps)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

Write-Host "==> Creating virtual environment..."
if (-not (Test-Path ".venv")) {
    py -3 -m venv .venv
}

Write-Host "==> Installing Python dependencies..."
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "==> Installing spaCy English model..."
.\.venv\Scripts\python.exe -m pip install `
    "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl"

Write-Host "==> Verifying spaCy model..."
.\.venv\Scripts\python.exe -c "import spacy; spacy.load('en_core_web_sm'); print('spaCy model OK')"

Write-Host "==> Optional: generate sample files with: python scripts/generate_sample_formats.py"
Write-Host ""
Write-Host "Setup complete. Activate the venv and run:"
Write-Host "  .\.venv\Scripts\Activate.ps1"
Write-Host "  python -m uvicorn web.app:app --reload --host 127.0.0.1 --port 8000"

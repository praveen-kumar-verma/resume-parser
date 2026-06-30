# Verify every runnable step documented in README.md
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

$python = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Error "Virtual environment not found. Run scripts/setup.ps1 first."
}

$tempResume = Join-Path $env:TEMP "resume_parser_verify_resume.txt"

Write-Host "Step: pytest"
& $python -m pytest tests/ -v --tb=short

Write-Host "`nStep: create temp resume for CLI checks"
& $python -c "from tests.conftest import SAMPLE_RESUME_TEXT; open(r'$tempResume', 'w', encoding='utf-8').write(SAMPLE_RESUME_TEXT)"

Write-Host "`nStep: CLI basic parse"
& $python main.py $tempResume -o output.json

Write-Host "`nStep: CLI with config"
& $python main.py $tempResume --config config/extraction_rules.yaml -o output_config.json

Write-Host "`nStep: Python API smoke test"
& $python -c @"
from resume_parser import ResumeParser, configure_logging
configure_logging()
parser = ResumeParser.from_config_file('config/extraction_rules.yaml')
result = parser.parse_text(open(r'$tempResume', encoding='utf-8').read())
assert result.contact.email
print('API OK:', result.contact.full_name)
"@

Write-Host "`nStep: cleanup temp outputs"
Remove-Item $tempResume -ErrorAction SilentlyContinue
Remove-Item output.json, output_config.json -ErrorAction SilentlyContinue

Write-Host "`nAll README steps verified successfully."

# PMO Radar – Start Backend
# Run from the PMO_Radar directory

Write-Host "=== PMO Radar Backend ===" -ForegroundColor Cyan
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow

Set-Location "$PSScriptRoot"

# Create venv if it doesn't exist
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "Virtual environment created." -ForegroundColor Green
}

# Activate venv
& "venv\Scripts\Activate.ps1"

# Install requirements
pip install -r backend\requirements.txt --quiet

Write-Host "Starting FastAPI server on http://localhost:8000" -ForegroundColor Green
Write-Host "API docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""

# Run Uvicorn
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

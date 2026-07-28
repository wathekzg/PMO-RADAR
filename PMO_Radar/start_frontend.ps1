# PMO Radar – Start Frontend
# Run from the PMO_Radar directory

Write-Host "=== PMO Radar Frontend ===" -ForegroundColor Cyan
Write-Host "Installing Node dependencies..." -ForegroundColor Yellow

Set-Location "$PSScriptRoot\frontend"

# Install if node_modules missing
if (-not (Test-Path "node_modules")) {
    npm install
    Write-Host "Dependencies installed." -ForegroundColor Green
}

Write-Host "Starting Vite dev server on http://localhost:5173" -ForegroundColor Green
Write-Host ""

npm run dev

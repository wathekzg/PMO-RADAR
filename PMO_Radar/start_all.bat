@echo off
echo === PMO Radar - Starting all services ===
echo.
echo [1/2] Starting Backend (FastAPI)...
start "PMO Radar Backend" cmd /k "cd /d %~dp0 && powershell -ExecutionPolicy Bypass -File start_backend.ps1"

echo Waiting 5 seconds for backend to initialise...
timeout /t 5 /nobreak >nul

echo [2/2] Starting Frontend (Vite)...
start "PMO Radar Frontend" cmd /k "cd /d %~dp0 && powershell -ExecutionPolicy Bypass -File start_frontend.ps1"

echo.
echo Both services launched.
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:5173
echo   API docs: http://localhost:8000/docs
echo.
pause

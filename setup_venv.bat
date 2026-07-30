@echo off
rem ============================================================
rem  Recree l'environnement virtuel Python de facon portable.
rem  A lancer depuis le dossier du projet (PMO_Radar).
rem  Remplace toute copie manuelle de venv/, pyvenv.cfg ou
rem  activate.bat provenant d'un autre PC.
rem ============================================================

cd /d %~dp0

echo === Suppression de l'ancien venv (si present) ===
if exist venv (
    rmdir /s /q venv
)

echo === Creation d'un nouveau venv avec le Python de CE PC ===
python -m venv venv

if not exist venv\Scripts\activate.bat (
    echo ERREUR: la creation du venv a echoue. Verifie que Python est installe et dans le PATH.
    pause
    exit /b 1
)

echo === Activation du venv ===
call venv\Scripts\activate.bat

if exist requirements.txt (
    echo === Installation des dependances depuis requirements.txt ===
    pip install -r requirements.txt
) else (
    echo Aucun requirements.txt trouve. Installe tes dependances manuellement, par exemple:
    echo   pip install openpyxl pandas fastapi uvicorn
)

echo.
echo === Termine ! L'environnement virtuel est pret. ===
pause
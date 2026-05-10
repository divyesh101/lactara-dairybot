@echo off
REM Start the Lactara FastAPI backend on http://127.0.0.1:8000
REM
REM Just double-click this file (or run it from PowerShell).
REM The first request after startup is slow (~30 s) because the embedding
REM model loads into RAM. Subsequent requests are fast.

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [run-backend] ERROR: .venv not found.
    echo [run-backend] One-time setup: open PowerShell here and run:
    echo.
    echo     python -m venv .venv
    echo     .venv\Scripts\python.exe -m pip install --upgrade pip
    echo     .venv\Scripts\python.exe -m pip install -r requirements.txt
    echo     .venv\Scripts\python.exe scripts\rebuild_chroma.py
    echo     .venv\Scripts\python.exe scripts\backfill_metadata.py
    echo.
    pause
    exit /b 1
)

set PYTHONIOENCODING=utf-8
set ANONYMIZED_TELEMETRY=False
set HF_HUB_DISABLE_SYMLINKS_WARNING=1

echo [run-backend] Starting Uvicorn on http://127.0.0.1:8000  (Ctrl+C to stop)
echo.
".venv\Scripts\python.exe" -m uvicorn api:app --host 127.0.0.1 --port 8000 --reload

pause

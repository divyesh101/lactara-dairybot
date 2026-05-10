@echo off
REM ====================================================================
REM DairyBot one-shot bootstrap (run once on a new laptop after unzip).
REM
REM What this does:
REM   1. Checks Python and Node are installed
REM   2. Creates a fresh .venv and installs Python dependencies
REM   3. Runs `npm install` in frontend-react/
REM   4. Confirms .env is in place
REM
REM Run as:    double-click setup.bat
REM            (or open PowerShell here and type:  .\setup.bat )
REM
REM First run takes 10-25 minutes and ~5 GB of disk for the ML wheels
REM (torch, transformers, chromadb). Needs an internet connection.
REM ====================================================================

setlocal
cd /d "%~dp0"

echo.
echo ====================================================================
echo   DairyBot setup
echo ====================================================================
echo.

REM ---------------- Step 1: Python ------------------------------------
echo [1/5] Checking Python...
where python >nul 2>nul
if errorlevel 1 (
    echo   ERROR: python not found on PATH.
    echo   Install Python 3.10 or 3.11 from https://www.python.org/downloads/
    echo   and tick "Add python.exe to PATH" in the installer.
    pause
    exit /b 1
)
python --version
echo   OK.
echo.

REM ---------------- Step 2: Node --------------------------------------
echo [2/5] Checking Node.js...
where node >nul 2>nul
if errorlevel 1 (
    echo   ERROR: node not found on PATH.
    echo   Install Node 20 LTS from https://nodejs.org and reopen this window.
    pause
    exit /b 1
)
node --version
where npm >nul 2>nul
if errorlevel 1 (
    echo   ERROR: npm not found on PATH ^(reinstall Node.js LTS^).
    pause
    exit /b 1
)
npm --version
echo   OK.
echo.

REM ---------------- Step 3: .env --------------------------------------
echo [3/5] Checking .env...
if not exist ".env" (
    if exist ".env.example" (
        echo   .env not found. Copying .env.example -^> .env
        copy /Y ".env.example" ".env" >nul
        echo   IMPORTANT: open .env and fill in your real API keys before running.
    ) else (
        echo   ERROR: neither .env nor .env.example found.
        pause
        exit /b 1
    )
) else (
    echo   .env present.
)
echo.

REM ---------------- Step 4: Python venv + deps ------------------------
echo [4/5] Creating .venv and installing Python dependencies...
echo   ^(this is the slow step ^- 10-25 min on first run^)
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 (
        echo   ERROR: failed to create .venv. Check Python installation.
        pause
        exit /b 1
    )
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo   ERROR: pip install failed. See errors above.
    pause
    exit /b 1
)
echo   Python dependencies installed.
echo.

REM ---------------- Step 5: Frontend deps -----------------------------
echo [5/5] Installing frontend dependencies...
cd /d "%~dp0\frontend-react"
if not exist "node_modules" (
    call npm install
    if errorlevel 1 (
        echo   ERROR: npm install failed. See errors above.
        pause
        exit /b 1
    )
) else (
    echo   node_modules already present, skipping.
)
cd /d "%~dp0"
echo.

REM ---------------- Done ----------------------------------------------
echo ====================================================================
echo   Setup complete.
echo ====================================================================
echo.
echo   To run DairyBot, double-click:
echo       start-dairybot.bat
echo.
echo   That will start the backend, wait for it to be ready, then start
echo   the frontend. The browser will open at http://localhost:5173
echo.
pause
endlocal

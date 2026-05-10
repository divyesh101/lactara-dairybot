@echo off
REM Start the Lactara React frontend (Vite dev server) — opens browser on
REM http://localhost:5173. Make sure run-backend.bat is already running.

cd /d "%~dp0\frontend-react"

if not exist "node_modules" (
    echo [run-frontend] node_modules not found. Running one-time install...
    call npm install
    if errorlevel 1 (
        echo [run-frontend] npm install failed. See errors above.
        pause
        exit /b 1
    )
)

echo [run-frontend] Starting Vite dev server  (Ctrl+C to stop)
echo.
call npm run dev

pause

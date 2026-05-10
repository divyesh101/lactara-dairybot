@echo off
REM One-click launcher: starts the backend, waits until it is actually ready,
REM then starts the frontend. The user no longer races the embedding-model
REM warm-up window (~30 s) and "Failed to fetch" cannot happen at boot.

setlocal
cd /d "%~dp0"

start "Lactara Backend"  cmd /k "%~dp0run-backend.bat"

echo.
echo [start-dairybot] Backend launching. Polling http://127.0.0.1:8000/health
echo [start-dairybot] until it reports ready (embedding model takes ~30 s)...
echo.

REM Poll /health for up to 120 seconds. PowerShell exits 0 only when the
REM endpoint returns HTTP 200 AND the JSON body has status == "ready".
powershell -NoProfile -Command ^
  "$deadline=(Get-Date).AddSeconds(120);" ^
  "while ((Get-Date) -lt $deadline) {" ^
  "  try {" ^
  "    $r = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 3;" ^
  "    if ($r.status -eq 'ready') { Write-Host '[start-dairybot] Backend ready.'; exit 0 }" ^
  "  } catch {}" ^
  "  Start-Sleep -Milliseconds 1500;" ^
  "}; Write-Host '[start-dairybot] Backend did not become ready in 120 s.'; exit 1"

if errorlevel 1 (
    echo.
    echo [start-dairybot] Backend never became ready. Check the backend window
    echo                  for errors before launching the frontend.
    pause
    exit /b 1
)

start "Lactara Frontend" cmd /k "%~dp0run-frontend.bat"

echo.
echo [start-dairybot] Both services running:
echo   Backend  - http://127.0.0.1:8000
echo   Frontend - http://localhost:5173 (auto-opens in browser)
echo.
echo Close those windows (or Ctrl+C inside them) to stop the app.
echo.
endlocal

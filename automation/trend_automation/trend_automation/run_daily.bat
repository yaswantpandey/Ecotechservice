@echo off
setlocal
cd /d "%~dp0"

if not exist "logs" mkdir "logs"
set "LOGFILE=logs\run_daily.log"

echo ================================================================================ >> "%LOGFILE%"
echo [%DATE% %TIME%] Starting trend_automation daily run >> "%LOGFILE%"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py --once >> "%LOGFILE%" 2>&1
) else (
    python main.py --once >> "%LOGFILE%" 2>&1
)

set "RC=%ERRORLEVEL%"
echo [%DATE% %TIME%] Finished with exit code %RC% >> "%LOGFILE%"
exit /b %RC%

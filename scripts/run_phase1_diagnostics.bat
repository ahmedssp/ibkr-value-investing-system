@echo off
setlocal
rem Paper-only, read-only diagnostics. TWS Paper must be running with the API enabled.
rem Usage: scripts\run_phase1_diagnostics.bat [--dry-run]
cd /d "%~dp0.."
python scripts\phase1_diagnostics.py %*
set "EXIT_CODE=%ERRORLEVEL%"
echo.
echo Diagnostics exit code: %EXIT_CODE%  (0 ok, 2 refused by a guard, 3 connection failure)
pause
exit /b %EXIT_CODE%

@echo off
setlocal
set "PYTHON=C:\Program Files\Python313\python.exe"
if not exist "%PYTHON%" (
  echo Python executable not found: %PYTHON%
  echo Edit run_audit.bat and set the correct Python path.
  pause
  exit /b 1
)
"%PYTHON%" "%~dp0ibkr_api_capability_audit.py" %*
set "EXIT_CODE=%ERRORLEVEL%"
echo.
echo Audit exit code: %EXIT_CODE%
pause
exit /b %EXIT_CODE%

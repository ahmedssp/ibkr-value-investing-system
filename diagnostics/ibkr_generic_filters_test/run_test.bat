@echo off
setlocal
python ibkr_generic_filters_test.py
if errorlevel 1 (
  echo.
  echo Filter test failed. Review the output and error above.
) else (
  echo.
  echo Filter test completed. Check the output folder.
)
pause

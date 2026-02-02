@echo off
setlocal

REM Run from the directory containing this script
cd /d %~dp0

echo [1/2] Installing dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo [2/2] Running tests...
python -m pytest -q

set EXITCODE=%ERRORLEVEL%
if %EXITCODE%==0 (
  echo.
  echo ALL TESTS PASSED
) else (
  echo.
  echo TESTS FAILED with exit code %EXITCODE%
)

exit /b %EXITCODE%

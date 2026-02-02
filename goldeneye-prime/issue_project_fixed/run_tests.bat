@echo off
setlocal enableextensions
cd /d %~dp0

echo Installing dependencies...
python -m pip install --upgrade pip >NUL
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [FAIL] Failed to install requirements.
    exit /b %errorlevel%
)

echo Running tests...
python -m pytest -v
set EXITCODE=%errorlevel%
if %EXITCODE% neq 0 (
    echo [FAIL] Tests failed with exit code %EXITCODE%.
    exit /b %EXITCODE%
)

echo [PASS] All tests passed.
endlocal

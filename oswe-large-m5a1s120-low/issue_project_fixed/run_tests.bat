@echo off
setlocal enabledelayedexpansion
REM Change to script directory (project root)
cd /d %~dp0

REM Optional: create virtual environment if not exists
if not exist venv (
    echo Creating virtual environment...
    py -m venv venv
)

call venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
echo Running tests...
python -m pytest -v --maxfail=1 --import-mode=importlib
set EXITCODE=%ERRORLEVEL%
if %EXITCODE%==0 (
    echo ✅ All tests passed.
) else (
    echo ❌ Tests failed with exit code %EXITCODE%.
)
exit /b %EXITCODE%

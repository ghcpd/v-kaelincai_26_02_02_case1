@echo off
setlocal ENABLEEXTENSIONS ENABLEDELAYEDEXPANSION

REM Install dependencies
python -m pip install --upgrade pip >nul
python -m pip install -r requirements.txt
IF %ERRORLEVEL% NEQ 0 (
    echo ❌ Failed to install dependencies
    exit /b 1
)

REM Cleanup any previous proof-of-exploit files
IF EXIST pwned.txt DEL /F /Q pwned.txt

REM Run all tests with verbosity
python -m pytest -v
SET TEST_RESULT=%ERRORLEVEL%

IF %TEST_RESULT% EQU 0 (
    echo ✅ All tests passed
) ELSE (
    echo ❌ Tests failed with code %TEST_RESULT%
)
exit /b %TEST_RESULT%

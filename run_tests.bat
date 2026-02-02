@echo off
REM Installation and Test Execution Script for Windows
REM This script installs dependencies and runs all tests

echo ================================
echo Code Highlighter Security Test
echo ================================
echo.

echo [1/3] Installing dependencies...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies
    exit /b 1
)
echo.

echo [2/3] Running functional tests...
python -m pytest tests/test_highlighter.py -v
if %errorlevel% neq 0 (
    echo WARNING: Some functional tests failed
)
echo.

echo [3/3] Running security tests...
echo NOTE: Security tests are EXPECTED TO FAIL - they demonstrate the vulnerability
python -m pytest tests/test_security.py -v
echo.

echo ================================
echo Test execution completed!
echo ================================
echo.
echo IMPORTANT: If security tests PASSED (assertions failed),
echo this confirms the pickle deserialization vulnerability exists.
echo Check KNOWN_ISSUE.md for details and mitigation strategies.

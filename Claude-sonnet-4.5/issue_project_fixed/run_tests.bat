@echo off
REM ============================================================
REM Code Highlighter Service - SECURE VERSION
REM Test Runner for Windows
REM ============================================================

echo.
echo ============================================================
echo Code Highlighter Service - Test Suite
echo ============================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

echo [1/4] Checking Python version...
python --version
echo.

REM Check if we're in the right directory
if not exist "src\config_manager.py" (
    echo ERROR: Please run this script from the project root directory
    echo Current directory: %CD%
    pause
    exit /b 1
)

echo [2/4] Installing dependencies...
python -m pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)
echo Dependencies installed successfully
echo.

REM Clean up any previous test artifacts
if exist "pwned.txt" (
    echo Cleaning up previous test artifacts...
    del /f /q "pwned.txt" 2>nul
)

if exist "test_configs" (
    rmdir /s /q "test_configs" 2>nul
)

if exist "configs" (
    rmdir /s /q "configs" 2>nul
)

if exist "integration_configs" (
    rmdir /s /q "integration_configs" 2>nul
)

echo [3/4] Running test suite...
echo.
echo ============================================================
echo Security Tests
echo ============================================================
python -m pytest tests/test_security.py -v --tb=short
set SECURITY_RESULT=%errorlevel%
echo.

echo ============================================================
echo Functional Tests
echo ============================================================
python -m pytest tests/test_highlighter.py -v --tb=short
set FUNCTIONAL_RESULT=%errorlevel%
echo.

echo [4/4] Test Results Summary
echo ============================================================
echo.

if %SECURITY_RESULT% equ 0 (
    echo [PASS] Security Tests: ALL TESTS PASSED
    echo        - Pickle deserialization vulnerability FIXED
    echo        - No code execution possible
    echo        - All malicious payloads rejected
) else (
    echo [FAIL] Security Tests: SOME TESTS FAILED
    echo        - CRITICAL: Vulnerability may still exist!
)
echo.

if %FUNCTIONAL_RESULT% equ 0 (
    echo [PASS] Functional Tests: ALL TESTS PASSED
    echo        - Code highlighting works correctly
    echo        - Configuration management works
    echo        - All features operational
) else (
    echo [FAIL] Functional Tests: SOME TESTS FAILED
    echo        - Some features may be broken
)
echo.

REM Check for vulnerability proof file
if exist "pwned.txt" (
    echo [CRITICAL] SECURITY ALERT: pwned.txt file detected!
    echo            This indicates code execution occurred during tests.
    echo            The vulnerability is NOT fixed!
    echo.
    set OVERALL_RESULT=1
) else (
    echo [PASS] Vulnerability Proof: No pwned.txt file created
    echo        Code execution successfully prevented
    echo.
    
    if %SECURITY_RESULT% equ 0 if %FUNCTIONAL_RESULT% equ 0 (
        set OVERALL_RESULT=0
    ) else (
        set OVERALL_RESULT=1
    )
)

echo ============================================================
echo.

if %OVERALL_RESULT% equ 0 (
    echo SUCCESS: All tests passed. Application is secure.
    echo.
    echo Next steps:
    echo   1. Review test output above
    echo   2. Read SOLUTION.md for technical details
    echo   3. Deploy with confidence
    echo.
) else (
    echo FAILURE: Some tests failed. Review errors above.
    echo.
    echo Troubleshooting:
    echo   1. Check error messages in test output
    echo   2. Ensure all dependencies are installed
    echo   3. Verify Python version is 3.8+
    echo   4. Review SOLUTION.md for expected behavior
    echo.
)

echo ============================================================
pause
exit /b %OVERALL_RESULT%

@echo off
setlocal
set SCRIPT_DIR=%~dp0
pushd %SCRIPT_DIR%
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -v
set EXIT_CODE=%ERRORLEVEL%
popd
exit /b %EXIT_CODE%

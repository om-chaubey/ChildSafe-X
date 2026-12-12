@echo off
setlocal
cd /d "%~dp0backend"
set "PYTHONIOENCODING=utf-8"
set "CSX_PYTHON="
if exist ".venv\Scripts\python.exe" set "CSX_PYTHON=%CD%\.venv\Scripts\python.exe"
if defined CSX_PYTHON goto ready
if not exist "%~dp0..\..\.build\prototype-deps\fastapi" goto system_python
if not exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" goto system_python
set "CSX_PYTHON=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
set "PYTHONPATH=%~dp0..\..\.build\prototype-deps"
goto ready
:system_python
where python >nul 2>nul
if errorlevel 1 goto missing
set "CSX_PYTHON=python"
:ready
if /i "%~1"=="--check" goto check
echo ChildSafe-X: college demonstration
echo.
echo Open http://127.0.0.1:8017/ in Chrome or Edge.
echo Keep this window open while demonstrating. Press Ctrl+C to stop.
echo Default: offline. Teachers can enable online AI using their own API key.
echo School logins are created in backend\var\DEMO_LOGINS.txt after startup.
echo.
"%CSX_PYTHON%" -m uvicorn app.main:app --host 127.0.0.1 --port 8017 --no-access-log
echo.
echo If the address is already in use, open the browser link above.
echo If a module is missing, follow START_HERE.md to install dependencies.
pause
exit /b
:check
"%CSX_PYTHON%" -c "from app.main import app; print('ChildSafe-X imports successfully; launcher environment is ready.')"
exit /b %ERRORLEVEL%
:missing
echo Python is not available. Follow START_HERE.md for setup on a new computer.
pause

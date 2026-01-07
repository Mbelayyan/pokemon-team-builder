@echo off
setlocal
title Pokemon Team Builder - Setup and Run

cd /d "%~dp0"

REM 1) Ensure venv exists
if not exist "backend\.venv\Scripts\python.exe" (
  echo Creating virtual environment...
  python -m venv backend\.venv
)

REM 2) Install requirements
echo Installing dependencies...
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

REM 3) Start backend in new window (correct venv path inside backend)
echo Starting backend...
start "Backend" powershell -NoExit -ExecutionPolicy Bypass -Command ^
  "cd '%~dp0backend'; .\.venv\Scripts\python.exe -m uvicorn app:app --reload --port 8000"

REM 4) Run CLI (use same venv)
timeout /t 2 >nul
echo Starting CLI...
backend\.venv\Scripts\python.exe "%~dp0cli\prompt_cli.py"

pause

@echo off
rem Run from source: auto create venv and install deps on first run
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ from https://www.python.org first.
    pause
    exit /b 1
)

if not exist .venv (
    echo Creating venv ...
    python -m venv .venv || exit /b 1
)
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
python main.py

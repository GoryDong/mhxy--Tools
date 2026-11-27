@echo off
rem One-click Windows build: venv + deps + PyInstaller -^> dist\MHXY-Toolbox.exe
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ from https://www.python.org first.
    pause
    exit /b 1
)

if not exist .venv (
    echo [1/4] Creating venv ...
    python -m venv .venv || goto :err
)
call .venv\Scripts\activate.bat

echo [2/4] Installing dependencies ...
python -m pip install --upgrade pip || goto :err
pip install -r requirements.txt || goto :err
pip install pyinstaller || goto :err

echo [3/4] Generating icon ...
if not exist assets\icon.ico call .venv\Scripts\python.exe tools\make_icon.py || goto :err

echo [4/4] Building exe ...
pyinstaller --clean --noconfirm mhxy-toolbox.spec || goto :err

echo.
echo Build OK: dist\MHXY-Toolbox.exe
pause
exit /b 0

:err
echo Build FAILED.
pause
exit /b 1

@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================================
echo  Cross-Platform File Renaming ^& Regex Studio - Local Launcher
echo ============================================================================

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Virtual environment not found. Creating .venv...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv. Ensure Python 3.11+ is on PATH.
        exit /b 1
    )
    echo [INFO] Installing dependencies from requirements.txt...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        exit /b 1
    )
)

if not exist "assets\app_icon.ico" (
    echo [INFO] Generating application icon...
    ".venv\Scripts\python.exe" scripts\generate_icon.py
    if errorlevel 1 (
        echo [ERROR] Failed to generate assets\app_icon.ico.
        exit /b 1
    )
)

echo [INFO] Launching File Renaming ^& Regex Studio...
".venv\Scripts\python.exe" -m src.main
endlocal

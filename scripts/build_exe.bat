@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0\.."

echo ============================================================================
echo  Building Standalone Executable: FileRenamingRegexStudio.exe
echo ============================================================================

if not exist ".venv\Scripts\activate.bat" (
    echo [ERROR] Virtual environment .venv not found. Run run_local.bat or create .venv first.
    exit /b 1
)

call ".venv\Scripts\activate.bat"

echo [1/3] Running automated unit test suite (pytest)...
pytest
if errorlevel 1 (
    echo [ERROR] Unit tests failed. Aborting build.
    exit /b 1
)

echo [2/3] Generating multi-resolution icon asset...
python scripts\generate_icon.py
if errorlevel 1 (
    echo [ERROR] Icon generation failed. Aborting build.
    exit /b 1
)

echo [3/3] Compiling standalone Windows executable via PyInstaller...
pyinstaller --clean --noconfirm build_windows.spec
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    exit /b 1
)

if not exist "dist\FileRenamingRegexStudio.exe" (
    echo [ERROR] Expected binary dist\FileRenamingRegexStudio.exe was not produced.
    exit /b 1
)

echo [SUCCESS] Built standalone binary: dist\FileRenamingRegexStudio.exe
exit /b 0

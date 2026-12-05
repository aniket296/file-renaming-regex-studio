@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0\.."

echo ============================================================================
echo  Building Windows Installer: FileRenamingRegexStudio_Setup.exe
echo ============================================================================

call "scripts\build_exe.bat"
if errorlevel 1 (
    echo [ERROR] Executable build failed. Aborting installer pipeline.
    exit /b 1
)

set "ISCC_EXE="

if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" (
    set "ISCC_EXE=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
) else if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" (
    set "ISCC_EXE=%ProgramFiles%\Inno Setup 6\ISCC.exe"
) else if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" (
    set "ISCC_EXE=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
) else (
    for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do (
        if not defined ISCC_EXE set "ISCC_EXE=%%I"
    )
)

if not defined ISCC_EXE (
    echo.
    echo [NOTICE] Inno Setup 6 compiler ^(ISCC.exe^) was not found on this machine.
    echo [NOTICE] Your standalone executable is ready at: dist\FileRenamingRegexStudio.exe
    echo [NOTICE] To compile the Windows installer, install Inno Setup 6 from:
    echo          https://jrsoftware.org/isdl.php
    echo          and re-run scripts\build_installer.bat.
    exit /b 0
)

echo [INFO] Found Inno Setup compiler: "%ISCC_EXE%"
"%ISCC_EXE%" "installer\setup.iss"
if errorlevel 1 (
    echo [ERROR] Inno Setup compilation failed.
    exit /b 1
)

echo [SUCCESS] Built Windows installer: dist_installer\FileRenamingRegexStudio_Setup.exe
exit /b 0

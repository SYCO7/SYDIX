@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if exist ".sydix-venv\Scripts\python.exe" (
    ".sydix-venv\Scripts\python.exe" bootstrap.py %*
) else (
    where py >nul 2>&1
    if errorlevel 1 (
        python bootstrap.py %*
    ) else (
        py -3 bootstrap.py %*
    )
)
if errorlevel 1 (
    echo Startup failed. Check that Python 3.11 or newer is installed.
    pause
    exit /b 1
)

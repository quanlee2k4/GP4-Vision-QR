@echo off
setlocal
cd /d "%~dp0"
if not defined GP4_CAMERA_IP (
    start "" "index.html"
    exit /b
)
py -3 -V >nul 2>&1
if errorlevel 1 (
    python app.py
) else (
    py -3 app.py
)
if errorlevel 1 pause

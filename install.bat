@echo off
setlocal
echo ============================================
echo   IndexTTS 2.5 Windows One-Click Installer
echo ============================================
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0SETUP.ps1" %*
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Setup failed with exit code %ERRORLEVEL%.
    pause
    exit /b %ERRORLEVEL%
)
echo.
echo [SUCCESS] IndexTTS 2.5 setup complete!
pause

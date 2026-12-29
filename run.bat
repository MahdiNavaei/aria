@echo off
setlocal
cd /d "%~dp0"

powershell -NoLogo -NoProfile -ExecutionPolicy Bypass -File "scripts\windows\run-dev.ps1" %*

set EXIT_CODE=%ERRORLEVEL%
if not "%EXIT_CODE%"=="0" (
  echo.
  echo Failed to launch services. Exit code: %EXIT_CODE%
)
exit /b %EXIT_CODE%

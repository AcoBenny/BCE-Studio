@echo off
setlocal
py -3 --version >nul 2>&1
if not errorlevel 1 goto pylauncher
python --version >nul 2>&1
if errorlevel 1 (
  echo Python 3 is required and must already be installed.
  exit /b 1
)
python "%~dp0pilot.py" %*
exit /b %errorlevel%

:pylauncher
py -3 "%~dp0pilot.py" %*
exit /b %errorlevel%

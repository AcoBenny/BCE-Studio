@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%~dp0product.py" %*
  exit /b !errorlevel!
)
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3 is required. No installation is performed.
  exit /b 1
)
python "%~dp0product.py" %*
exit /b !errorlevel!

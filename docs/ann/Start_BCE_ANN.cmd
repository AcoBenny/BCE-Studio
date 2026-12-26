@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
if exist "%~dp0BCE-ANN-Alpha.exe" goto exe
if exist "%~dp0runtime\python.exe" goto bundled
py -3.12 -B -c "import sys; sys.exit(0 if sys.version_info >= (3,12) else 2)" >nul 2>nul
if errorlevel 1 (
  echo HOLD: Python 3.12 or the bundled Windows runtime is required.
  pause
  exit /b 2
)
py -3.12 -E -s -B "%~dp0docs\ann\product_server.py" %*
exit /b %errorlevel%

:exe
"%~dp0BCE-ANN-Alpha.exe" %*
exit /b %errorlevel%
:bundled
"%~dp0runtime\python.exe" -E -s -B "%~dp0docs\ann\product_server.py" %*
exit /b %errorlevel%

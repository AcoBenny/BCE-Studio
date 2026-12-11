@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if errorlevel 1 goto python
py -3 -B imagination.py --reference --data "%LOCALAPPDATA%\BCEStudio\reference" --open
if errorlevel 1 pause
exit /b
:python
where python.exe >nul 2>nul
if errorlevel 1 (
  echo Python 3 is required. Install it separately from an authorized source.
  pause
  exit /b 2
)
python -B imagination.py --reference --data "%LOCALAPPDATA%\BCEStudio\reference" --open
if errorlevel 1 pause

@echo off
setlocal
cd /d "%~dp0"
set "EXE=%~dp0..\BCE-011-D\target\release\bce-native-runtime.exe"
if not exist "%EXE%" (
  echo Native runtime is not built. No automatic fallback or installation.
  pause
  exit /b 2
)
where py.exe >nul 2>nul
if errorlevel 1 goto python
py -3 -B cognition.py --exe "%EXE%" --data "%LOCALAPPDATA%\BCEStudio\native" --open
if errorlevel 1 pause
exit /b
:python
where python.exe >nul 2>nul
if errorlevel 1 (
  echo Python 3 is required for the local Studio adapter.
  pause
  exit /b 2
)
python -B cognition.py --exe "%EXE%" --data "%LOCALAPPDATA%\BCEStudio\native" --open
if errorlevel 1 pause

@echo off
setlocal
cd /d "%~dp0"
set "EXE=%~dp0..\BCE-011-D\target\release\bce-native-runtime.exe"
if not exist "%EXE%" (
  echo Native candidate not built. Run QUALIFY_WINDOWS.cmd first.
  pause
  exit /b 2
)
py -3 -B prepare_port.py
if errorlevel 1 goto failed
py -3 -B plasticity22.py --exe "%EXE%" --data "%LOCALAPPDATA%\BCEStudio\native-candidate" --open
if errorlevel 1 goto failed
exit /b 0
:failed
echo HOLD. No fallback or automatic retry.
pause
exit /b 1

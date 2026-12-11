@echo off
setlocal
cd /d "%~dp0"
py -3 -B prepare_port.py
if errorlevel 1 goto failed
py -3 -B plasticity22.py --reference --data "%LOCALAPPDATA%\BCEStudio\reference" --open
if errorlevel 1 goto failed
exit /b 0
:failed
echo HOLD. Inspect the error above.
pause
exit /b 1

@echo off
rem Windows Native preflight only. No downloads or Linux binary execution.
py -3 "%~dp0operator_kit.py"
if errorlevel 1 exit /b 2
echo HOLD_REFERENCE - Windows native execution not qualified.
exit /b 0

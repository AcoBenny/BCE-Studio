@echo off
rem Model-free public packet verification only. No model or binary execution.
py -3 "%~dp0..\readiness.py" --platform windows
set "status=%errorlevel%"
pause
exit /b %status%

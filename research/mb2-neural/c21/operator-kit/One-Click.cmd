@echo off
rem Model-free archive verification only. No binary execution or downloads.
py -3 "%~dp0readiness.py" --platform windows
exit /b %errorlevel%

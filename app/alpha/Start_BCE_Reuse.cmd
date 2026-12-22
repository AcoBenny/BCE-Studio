@echo off
setlocal
cd /d "%~dp0"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0app\alpha\bootstrap.ps1" -ReuseParentRuntime
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" pause
exit /b %RC%

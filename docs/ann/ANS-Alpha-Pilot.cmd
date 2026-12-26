@echo off
setlocal
rem Existing Python only. No acquisition or installation.
set "BCE_PY="
for /f "delims=" %%i in ('where python.exe 2^>nul') do if /i not "%%~dpi"=="%LOCALAPPDATA%\Microsoft\WindowsApps\" if not defined BCE_PY set "BCE_PY=%%i"
if not defined BCE_PY goto missing
"%BCE_PY%" -B "%~dp0alpha_pilot.py" --interactive
set "RESULT=%ERRORLEVEL%"
goto done
:missing
echo HOLD: Existing Python 3.12+ on PATH is required.
set "RESULT=2"
:done
echo Review the result and local report path above.
pause
exit /b %RESULT%

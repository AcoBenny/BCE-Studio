@echo off
setlocal
rem Existing Python on PATH only; skip the Windows Store execution alias.
set "BCE_PY="
for /f "delims=" %%i in ('where python.exe 2^>nul') do if /i not "%%~dpi"=="%LOCALAPPDATA%\Microsoft\WindowsApps\" if not defined BCE_PY set "BCE_PY=%%i"
if not defined BCE_PY goto missing
"%BCE_PY%" -B "%~dp0local_preflight.py"
goto done
:missing
echo HOLD: Existing Python 3.12+ on PATH is required.
:done
echo Real admission remains HOLD. Review the report or error above.
pause
exit /b 2

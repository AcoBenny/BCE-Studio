@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0runtime\python.exe" (
  "%~dp0runtime\python.exe" -E -s -B -X utf8 "%~dp0cog005_launch.py"
  goto done
)
where py.exe >nul 2>nul
if errorlevel 1 (
  echo HOLD: existing Windows x64 Python 3.12+ launcher required. No installation.
  pause
  exit /b 2
)
py -3 -E -s -B -X utf8 "%~dp0cog005_launch.py"
:done
set "RESULT=%ERRORLEVEL%"
echo Exit: %RESULT%
pause
exit /b %RESULT%

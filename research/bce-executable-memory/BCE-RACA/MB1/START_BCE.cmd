@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
rem Existing Python only. No py install manager, download, PATH executable or UAC.
if defined BCE_PYTHON goto explicit
if exist "%~dp0runtime\python.exe" (
  set "BCE_PYTHON=%~dp0runtime\python.exe"
  goto run
)
for %%V in (314 313 312) do (
  if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" (
    set "BCE_PYTHON=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
    goto run
  )
  if exist "%ProgramFiles%\Python%%V\python.exe" (
    set "BCE_PYTHON=%ProgramFiles%\Python%%V\python.exe"
    goto run
  )
)
echo HOLD: Python Windows x64 3.12+ not found in known local locations.
echo Set BCE_PYTHON to the exact path of an existing trusted python.exe.
echo No automatic installation. See README.
pause
exit /b 2
:explicit
if not exist "%BCE_PYTHON%" (
  echo HOLD: BCE_PYTHON path unavailable.
  pause
  exit /b 2
)
:run
"%BCE_PYTHON%" -E -s -B -X utf8 "%~dp0mb1_bootstrap.py" %*
set "RESULT=%ERRORLEVEL%"
echo BCE exit: %RESULT%
pause
exit /b %RESULT%

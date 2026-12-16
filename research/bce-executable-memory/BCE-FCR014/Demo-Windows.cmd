@echo off
setlocal
set "PY=py -3"
py -3 --version >nul 2>&1
if not errorlevel 1 goto ready
set "PY=python"
python --version >nul 2>&1
if errorlevel 1 goto missing
:ready
set "OUT=%TEMP%\BCE-FCR014-%RANDOM%-%RANDOM%"
mkdir "%OUT%" || goto failed
%PY% "%~dp0import_corpus.py" "%~dp0corpus.jsonl" packet "%OUT%\packet.json" || goto failed
%PY% "%~dp0pilot.py" --db "%OUT%\memory.db" import "%OUT%\packet.json" || goto failed
%PY% "%~dp0pilot.py" --db "%OUT%\memory.db" ask --seed asyncio --fact import:collections || goto failed
%PY% "%~dp0pilot.py" --db "%OUT%\memory.db" export "%OUT%\backup.zip" || goto failed
%PY% "%~dp0pilot.py" --db "%OUT%\restored.db" restore "%OUT%\backup.zip" || goto failed
%PY% "%~dp0pilot.py" --db "%OUT%\restored.db" stats || goto failed
echo.
echo BCE pilot files retained at "%OUT%"
pause
exit /b 0
:missing
echo Python 3 is required and must already be installed.
:failed
echo Pilot failed; inspect output. Files, if created, are retained.
pause
exit /b 1

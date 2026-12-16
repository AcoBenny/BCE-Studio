@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Python 3 is required. No installation is performed.
    pause
    exit /b 1
  )
  set "PYTHON=python"
) else (
  set "PYTHON=py -3"
)
set "WORK=%TEMP%\BCE-demo-%RANDOM%-%RANDOM%"
mkdir "%WORK%" || goto failed
%PYTHON% demo.py "%WORK%" || goto failed
%PYTHON% product.py --db "%WORK%\memory.db" import "%WORK%\initial.json" || goto failed
%PYTHON% product.py --db "%WORK%\memory.db" ask --seed building --fact power_available --word 1 2 3 || goto failed
%PYTHON% product.py --db "%WORK%\memory.db" consolidate --seed building --fact power_available || goto failed
%PYTHON% product.py --db "%WORK%\memory.db" import "%WORK%\counterexample.json" || goto failed
%PYTHON% product.py --db "%WORK%\memory.db" consolidate --seed building --fact power_available || goto failed
%PYTHON% product.py --db "%WORK%\memory.db" import "%WORK%\correction.json" || goto failed
%PYTHON% product.py --db "%WORK%\memory.db" consolidate --seed building --fact power_available || goto failed
%PYTHON% product.py --db "%WORK%\memory.db" export "%WORK%\backup.zip" || goto failed
%PYTHON% product.py --db "%WORK%\restored.db" restore "%WORK%\backup.zip" || goto failed
%PYTHON% product.py --db "%WORK%\restored.db" hypotheses --seed building --fact power_available || goto failed
echo Demo files: %WORK%
pause
exit /b 0
:failed
echo Demo failed. See preceding error. Work directory: %WORK%
pause
exit /b 1

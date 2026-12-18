@echo off
setlocal
cd /d "%~dp0"
echo BCE O2 Windows - preflight only. No model or evaluator execution.
where python >nul 2>nul || exit /b 2
python -c "import platform,sys,shutil; print(platform.platform(), platform.machine()); print({x:bool(shutil.which(x)) for x in ('git','cmake','ninja','cl','dumpbin')}); print('HOLD_REFERENCE: independent admission and real Windows custody pending'); sys.exit(0 if sys.platform=='win32' else 2)"
set "status=%errorlevel%"
pause
exit /b %status%

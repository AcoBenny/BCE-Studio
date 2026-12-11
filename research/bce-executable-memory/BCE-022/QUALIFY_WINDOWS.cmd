@echo off
setlocal
cd /d "%~dp0"
where cargo.exe >nul 2>nul
if errorlevel 1 (
  echo HOLD: Rust toolchain required, minimum 1.89; no auto-install.
  pause
  exit /b 2
)
py -3 -B prepare_port.py
if errorlevel 1 goto failed
cargo test --manifest-path "..\BCE-011-D\Cargo.toml" --locked --offline --release > qualification_build.log 2>&1
if errorlevel 1 goto failed
cargo build --manifest-path "..\BCE-011-D\Cargo.toml" --locked --offline --release >> qualification_build.log 2>&1
if errorlevel 1 goto failed
py -3 -B qualify.py --exe "..\BCE-011-D\target\release\bce-native-runtime.exe" --full > qualification_windows.json 2> qualification_windows.stderr
if errorlevel 1 goto failed
echo Scoped native qualification finished. Review qualification_windows.json. No release certification.
pause
exit /b 0
:failed
echo HOLD. Review qualification_build.log and qualification_windows.stderr/json. No fallback or auto-retry.
pause
exit /b 1

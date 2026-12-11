@echo off
setlocal
cd /d "%~dp0"
set "CARGO_NET_OFFLINE=true"
py -3 -B prepare_r2.py || exit /b 1
py -3 -B test_r2.py || exit /b 1
py -3 -B test_port_r2.py || exit /b 1
cargo test --manifest-path native\BCE-011-D\Cargo.toml --locked --offline --release || exit /b 1
cargo build --manifest-path native\BCE-011-D\Cargo.toml --locked --offline --release || exit /b 1
set "EXE=native\BCE-011-D\target\release\bce-native-runtime.exe"
py -3 -B -u hosted_runner.py --exe "%EXE%" > native_result.log 2> native_diagnostics.log
set "RC=%ERRORLEVEL%"
py -3 -B -u benchmark_r2.py --exe "%EXE%" > benchmark_result.log 2> benchmark_diagnostics.log
if errorlevel 1 exit /b 1
exit /b %RC%

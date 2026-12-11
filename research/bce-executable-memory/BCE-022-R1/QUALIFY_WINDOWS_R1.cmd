@echo off
setlocal
cd /d "%~dp0"
set "CARGO_NET_OFFLINE=true"
py -3 -B prepare_r1.py || exit /b 1
py -3 -B test_session.py || exit /b 1
py -3 -B test_adapter.py || exit /b 1
cargo test --manifest-path ..\BCE-011-D\Cargo.toml --locked --offline --release || exit /b 1
cargo build --manifest-path ..\BCE-011-D\Cargo.toml --locked --offline --release || exit /b 1
set "EXE=..\BCE-011-D\target\release\bce-native-runtime.exe"
py -3 -B -u qualify_r1.py --exe "%EXE%" --full > native_result.json 2> native_diagnostics.log
if errorlevel 1 exit /b 1
py -3 -B -u benchmark_r1.py --exe "%EXE%" > benchmark_result.log 2> benchmark_diagnostics.log
exit /b %errorlevel%

"""Run the pinned legacy R2 suite on Windows with existing offline inputs."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cache", type=Path)
parser.add_argument("work", type=Path)
args = parser.parse_args()
source = Path(__file__).resolve().parents[3]
cache, work = args.cache.resolve(), args.work.resolve()
installed = Path.home() / "AppData" / "Local" / "BCEStudio"
if os.name != "nt" or work.is_relative_to(source) or work.is_relative_to(installed.resolve()):
    parser.error("Use Windows and an independent experimental scratch directory")
sys.path.insert(0, str(source / "tools/local-bridge"))
import bce_windows as win
from local_delivery import Delivery, sha256

pin = "8869f4ca85103ce3e0e1c81745836d20af444e7f"
delivery = Delivery("BCL-MB1-R2", pin, work, work)
print(f"Local R2 evidence: {delivery.work}", flush=True)
summary = {"legacy_engine_only": True, "source_checkpoint": pin}
try:
    delivery.acquire("AcoBenny/BCE-Studio", "research/bce-cognitive-lab", [source], True)
    research = delivery.checkout / "research/bce-executable-memory"
    temporary = delivery.work / "tmp"
    temporary.mkdir()
    cargo_home = delivery.work / "cargo"
    shutil.copytree(cache / "cargo/registry", cargo_home / "registry")
    toolchain = win.locate_rust(argparse.Namespace(cache=cache, rust_sysroot=None))
    if toolchain is None:
        raise RuntimeError("The pinned Rust toolchain is unavailable")
    env = dict(os.environ, TEMP=str(temporary), TMP=str(temporary), TMPDIR=str(temporary),
               PYTHONUTF8="1", PYTHONIOENCODING="utf-8", CARGO_HOME=str(cargo_home),
               CARGO_NET_OFFLINE="true", CARGO_TERM_COLOR="never", RUSTC=str(toolchain / "bin/rustc.exe"))
    if not win.configure_msvc(delivery, env):
        raise RuntimeError("MSVC and Windows SDK unavailable")
    log, _ = delivery.command("rust-identity", [env["RUSTC"], "-vV"], env=env)
    if win.RUST_COMMIT not in log.read_text():
        raise RuntimeError("Pinned compiler identity mismatch")
    delivery.command("r2-generate", [sys.executable, "-B", "BCE-022-R2/prepare_r2.py"],
                     cwd=research, env=env)
    r2 = research / "BCE-022-R2"
    target = work.parent / ("n-" + delivery.run_id[-8:])
    manifest = r2 / "native/BCE-011-D/Cargo.toml"
    cargo = toolchain / "bin/cargo.exe"
    for action in ("build", "test"):
        delivery.command("cargo-" + action, [cargo, action, "--manifest-path", manifest,
                         "--target-dir", target, "--locked", "--offline", "--release"],
                         cwd=research, env=env, timeout=360)
    exe = target / "release/bce-native-runtime.exe"
    summary["engine_sha256"] = sha256(exe)
    for stage, script in (("native-benchmark", "benchmark_r2.py"),
                          ("native-lifecycle", "hosted_runner.py")):
        delivery.command(stage, [sys.executable, "-B", "-u", script, "--exe", exe],
                         cwd=r2, env=env, timeout=420, allowed=(0, 1, 2))
except (OSError, RuntimeError, subprocess.SubprocessError) as err:
    summary["blocked"] = str(err)
finally:
    for index, step in enumerate(delivery.records, start=1):
        log = delivery.work / f"{index:02d}-{step['step']}.log"
        if log.is_file():
            step["log_sha256"] = sha256(log)
    summary["steps"] = delivery.records
    (delivery.work / "native-run.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary), flush=True)

sys.exit(2 if "blocked" in summary or any(step["status"] != "PASS" for step in delivery.records) else 0)

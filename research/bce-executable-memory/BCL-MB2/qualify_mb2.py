"""Qualify BCL-MB2 and the pinned R2.1 recovery fixtures with offline inputs."""

import argparse
import json
import os
import platform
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

pin = "0cdca6336ec51932bdc2397427cc053b5c791a83"
delivery = Delivery("BCL-MB2", pin, work, work)
print(f"Local MB2 evidence: {delivery.work}", flush=True)
summary = {"source_checkpoint": pin, "host": platform.platform(), "python": platform.python_version()}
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
    r21_log, _ = delivery.command("r21-generate", [sys.executable, "-B", "BCE-022-R2.1/prepare_r21.py"],
                                  cwd=research, env=env)
    identities = json.loads(r21_log.read_text(encoding="utf-8"))
    if identities != json.loads((research / "BCE-022-R2.1/generated.json").read_bytes()):
        raise RuntimeError("R2.1 generated manifest differs from the frozen identities")
    summary["generated_r21"] = identities
    target = work.parent / ("n-" + delivery.run_id[-8:])
    manifest = research / "BCE-022-R2/native/BCE-011-D/Cargo.toml"
    cargo = toolchain / "bin/cargo.exe"
    delivery.command("cargo-version", [cargo, "--version"], env=env)
    for action in ("build", "test"):
        delivery.command("cargo-" + action, [cargo, action, "--manifest-path", manifest,
                         "--target-dir", target, "--locked", "--offline", "--release"],
                         cwd=research, env=env, timeout=360)
    exe = target / "release/bce-native-runtime.exe"
    summary["engine_sha256"] = sha256(exe)
    summary["local_engine_path"] = str(exe)
    build_receipt = delivery.work / "engine.local.json"
    build_receipt.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    # Generated sources and the compiler input stay pinned. Only the MB2
    # implementation and its tests are overlaid from the experimental branch.
    for filename in ("native_registry.py", "test_native.py"):
        relative = Path("research/bce-executable-memory/BCL-MB2") / filename
        shutil.copyfile(source / relative, delivery.checkout / relative)
    commands = (
        ("native-registry", ["BCL-MB2/test_native.py", "--exe", exe], 420),
        ("r21-adapter", ["BCE-022-R2.1/test_adapter_r21.py", "Adapter"], 180),
        ("r21-fixture", ["BCE-022-R2.1/test_recovery.py"], 180),
        ("r21-native-recovery", ["BCE-022-R2.1/native_checks_r21.py", "--exe", exe], 240),
        ("matched-r2-benchmark", ["BCE-022-R2/benchmark_r2.py", "--exe", exe], 720),
    )
    for stage, command, timeout in commands:
        try:
            delivery.command(stage, [sys.executable, "-B", "-u", *command],
                             cwd=research, env=env, timeout=timeout, allowed=(0, 1, 2))
        except RuntimeError as err:
            print(err, file=sys.stderr, flush=True)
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

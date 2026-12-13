"""Stage pinned offline Windows sources and run the complete MB6 Mega Batch."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RESEARCH = Path("research/bce-executable-memory")
CHECKPOINT = "f608af8b29af45ebb9954d47ce2a2ff5aafba6bb"
MB5 = "86c5495f86b9dd2e2308bba9f3751c4211eb36b8"
FREEZE_SHA = "44dc1106eb7fbc86d410e6ce02576c0d0759c9518f52892f0a36bbcc047a2b5a"
FILES = ("mb6_native.py", "mb6_lineage.py", "mb6_workload.py", "mb6_experiments.py", "mb6_batch.py")
sys.path.insert(0, str(HERE.parent / "BCL-MB4"))
from freeze import ENGINE_SHA256, validate_candidate, validate_freeze
from protocol import file_sha, require, write_json
sys.path.insert(0, str(REPO / "tools/local-bridge"))
from local_delivery import Delivery


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def protect(repo):
    git(repo, "diff", "--exit-code", CHECKPOINT, "--", ".", ":(exclude)research/bce-executable-memory/BCL-MB6")
    validate_candidate(repo)
    research = repo / RESEARCH
    require(validate_freeze(research / "BCL-MB4") == FREEZE_SHA, "MB4 frozen scaffold changed")
    require(git(repo, "rev-parse", MB5 + ":" + (RESEARCH / "BCL-MB5/RESULTS_WINDOWS.json").as_posix())
            == "35b73379ea094eba94186e747d28968ed1b37560", "Published MB5 result pin")
    require(git(repo, "hash-object", "--no-filters", (RESEARCH / "BCE-011-D/src/lib.rs").as_posix())
            == "b6302a577d9eb5ac9e375b6a78316feec4df802a", "Protected Rust pin")


def main(args):
    require(os.name == "nt" and args.work.parent.is_dir() and not args.work.is_relative_to(REPO)
            and not args.work.is_relative_to((Path.home() / "AppData/Local/BCEStudio").resolve()),
            "Independent Windows workspace required")
    require(shutil.disk_usage(args.work.parent).free >= 1024**3, "Insufficient disposable disk")
    require(args.engine.is_file() and file_sha(args.engine) == ENGINE_SHA256, "Qualified executable required")
    protect(REPO)
    bridge = Delivery("BCL-MB6", CHECKPOINT, args.work, args.work)
    print(f"MB6_WORK={bridge.work}", flush=True)
    pins = {name: file_sha(HERE / name) for name in (*FILES, "qualify.py")}
    receipt = {"checkpoint": CHECKPOINT, "engine_sha256": ENGINE_SHA256, "mb4_freeze_sha256": FREEZE_SHA,
               "harness_sha256": pins}
    try:
        bridge.acquire("AcoBenny/BCE-Studio", "research/bce-cognitive-lab", [REPO], True)
        protect(bridge.checkout)
        research = bridge.checkout / RESEARCH
        bench = research / "BCL-MB6"
        for name in FILES:
            shutil.copyfile(HERE / name, bench / name)
            require(file_sha(bench / name) == pins[name], "Staged MB6 harness differs")
        temp = bridge.work / "tmp"
        temp.mkdir()
        env = dict(os.environ, TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp), PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        generated, _ = bridge.command("r2-generate", [sys.executable, "-B", "BCE-022-R2/prepare_r2.py"],
                                      cwd=research, env=env)
        generated_map = json.loads(generated.read_bytes())
        require(generated_map == json.loads((research / "BCE-022-R2/generated.json").read_bytes()),
                "Frozen R2 generation mismatch")
        generated_pin = git(bridge.checkout, "hash-object", "--no-filters",
                            (RESEARCH / "BCE-022-R2/native/BCE-011-D/src/lib.rs").as_posix())
        require(generated_pin == "857bb6914226bfcea29f32f5897f5251894842ec", "Generated Rust pin differs")
        receipt["generated_rust_blob"] = generated_pin
        bridge.command("mb6-mega-batch", [sys.executable, "-B", "-u", bench / "mb6_batch.py",
                                         "--engine", args.engine, "--work", bridge.work / "batch",
                                         "--prior-c", args.prior_c, "--seconds", str(args.seconds)],
                       cwd=research, env=env, timeout=args.seconds + 40, allowed=(0, 1))
        protect(bridge.checkout)
        protect(REPO)
        receipt["protected_paths_after"] = "PASS"
    finally:
        for i, step in enumerate(bridge.records, 1):
            step["log_sha256"] = file_sha(bridge.work / f"{i:02d}-{step['step']}.log")
        receipt["steps"] = bridge.records
        write_json(bridge.work / "qualification.local.json", receipt)
    return int(any(step["status"] != "PASS" for step in bridge.records))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("engine", "work", "prior-c"):
        parser.add_argument("--" + arg, required=True, type=lambda s: Path(s).resolve())
    parser.add_argument("--seconds", type=int, default=3600)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 3600:
        parser.error("Choose at most 3600 seconds")
    raise SystemExit(main(args))

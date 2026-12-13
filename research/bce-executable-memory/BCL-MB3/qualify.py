"""Reproduce the Windows MB3 scope using the already qualified offline R2 binary."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BRANCH = "research/bce-cognitive-lab"
CHECKPOINT = "9ae0498a8ccda8fde73f04d59ff64093a8913909"
ENGINE_SHA256 = "e705dd71898e18f2469b4b1479d35e385ab91e5fb2801660a71c2356633d6b10"
FILES = ("catalog.py", "normalizer.py", "coordinator.py", "test_mb3.py", "transfer.py", "qwen.py")

sys.path.insert(0, str(REPO / "tools/local-bridge"))
from local_delivery import Delivery, sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--model-diagnostic", type=Path)
    args = parser.parse_args()
    exe, work = args.exe.resolve(), args.work.resolve()
    installed = Path.home() / "AppData" / "Local" / "BCEStudio"
    if os.name != "nt" or work.is_relative_to(REPO) or work.is_relative_to(installed.resolve()):
        parser.error("Use an independent Windows experimental directory")
    if not exe.is_file() or sha256(exe) != ENGINE_SHA256:
        parser.error("Exact MB2-qualified R2 binary required")
    delivery = Delivery("BCL-MB3", CHECKPOINT, work, work)
    print(f"Local evidence: {delivery.work}", flush=True)
    result = {"source_checkpoint": CHECKPOINT, "engine_sha256": ENGINE_SHA256,
              "host": platform.platform(), "source_sha256": {name: sha256(HERE / name) for name in FILES}}
    try:
        delivery.acquire("AcoBenny/BCE-Studio", BRANCH, [REPO], True)
        research = delivery.checkout / "research/bce-executable-memory"
        temporary = delivery.work / "tmp"
        temporary.mkdir()
        env = dict(os.environ, TEMP=str(temporary), TMP=str(temporary), TMPDIR=str(temporary),
                   PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        generated, _ = delivery.command("r2-generate", [sys.executable, "-B", "BCE-022-R2/prepare_r2.py"],
                                        cwd=research, env=env)
        values = json.loads(generated.read_bytes())
        if values != json.loads((research / "BCE-022-R2/generated.json").read_bytes()):
            raise RuntimeError("Frozen R2 generation mismatch")
        result["generated_r2"] = values
        lab = research / "BCL-MB3"
        for name in FILES:
            shutil.copyfile(HERE / name, lab / name)
        benchmark = ["BCL-MB3/transfer.py", "--exe", exe, "--work", delivery.work / "transfer"]
        if args.model_diagnostic:
            benchmark.extend(["--model-diagnostic", args.model_diagnostic.resolve()])
        for name, command, timeout in (
            ("mb3-controls", ["BCL-MB3/test_mb3.py", "--exe", exe], 300),
            ("visible-transfer", benchmark, 300),
        ):
            delivery.command(name, [sys.executable, "-B", "-u", *command], cwd=research,
                             env=env, timeout=timeout, allowed=(0, 1, 2))
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as err:
        result["blocked"] = str(err)
    finally:
        for index, row in enumerate(delivery.records, 1):
            log = delivery.work / f"{index:02d}-{row['step']}.log"
            if log.is_file():
                row["log_sha256"] = sha256(log)
        result["steps"] = delivery.records
        (delivery.work / "qualification.local.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result), flush=True)
    return 2 if "blocked" in result or any(row["status"] != "PASS" for row in delivery.records) else 0


if __name__ == "__main__":
    sys.exit(main())

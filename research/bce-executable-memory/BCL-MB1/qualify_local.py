"""Run the BCL-MB1 reference suites with the Local Bridge and isolated scratch."""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
REPO = RESEARCH.parent.parent
CHECKPOINT = "8869f4ca85103ce3e0e1c81745836d20af444e7f"

sys.path.insert(0, str(REPO / "tools" / "local-bridge"))
from local_delivery import Delivery, sha256

SUITES = (
    ("registry", ("BCL-MB1/test_registry.py",)),
    ("compiler", ("BCE-013/test_compiler.py",)),
    ("composition", ("BCE-015/composition.py",)),
    ("fixture-guards", ("BCE-016/test_qualify.py",)),
    ("fixture", ("BCE-016/qualify.py", "--fixture")),
    ("plasticity", ("BCE-021/test_plasticity.py",)),
    ("studio", ("BCE-017/test_studio.py",)),
    ("studio-http", ("BCE-017/test_http.py",)),
    ("evolution", ("BCE-018/test_evolution.py",)),
    ("cognition", ("BCE-019/test_cognition.py",)),
    ("imagination", ("BCE-020/test_imagination.py",)),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="Local scratch root outside the checkout")
    parser.add_argument("--step", action="append", choices=[step for step, _ in SUITES],
                        help="Run selected suites, in the same qualification order")
    args = parser.parse_args()
    scratch = args.work.resolve()
    installed = Path.home() / "AppData" / "Local" / "BCEStudio"
    if scratch.is_relative_to(REPO) or scratch.is_relative_to(installed.resolve()):
        parser.error("Choose an independent experimental scratch directory")
    git = shutil.which("git")
    if not git:
        parser.error("Git is required to verify checkpoint lineage")
    current = subprocess.check_output([git, "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    subprocess.run([git, "merge-base", "--is-ancestor", CHECKPOINT, current], cwd=REPO, check=True)
    delivery = Delivery("BCL-MB1", CHECKPOINT, scratch, scratch)
    temporary = delivery.work / "tmp"
    temporary.mkdir()
    env = dict(os.environ, TEMP=str(temporary), TMP=str(temporary), TMPDIR=str(temporary),
               PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    suites = [(step, command) for step, command in SUITES if args.step is None or step in args.step]
    print(f"Local results: {delivery.work}", flush=True)
    for step, command in suites:
        cwd = delivery.work if step == "studio-http" else RESEARCH
        try:
            log, _ = delivery.command(step, [sys.executable, "-B", RESEARCH / command[0], *command[1:]],
                                      cwd=cwd, env=env, timeout=420, allowed=(0, 1, 2))
        except RuntimeError as err:
            print(err, file=sys.stderr, flush=True)
            log = delivery.work / f"{len(delivery.records):02d}-{step}.log"
        if log.is_file():
            delivery.records[-1]["log_sha256"] = sha256(log)
    result = {"source_checkpoint": CHECKPOINT, "tested_head": current,
              "host": platform.system(), "python": platform.python_version(),
              "tests": delivery.records}
    (delivery.work / "suites.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result), flush=True)
    return 0 if all(row["status"] == "PASS" for row in delivery.records) else 1


if __name__ == "__main__":
    sys.exit(main())

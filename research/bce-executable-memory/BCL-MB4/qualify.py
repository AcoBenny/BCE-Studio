"""Local Bridge entry for frozen MB4 on Windows; private scoring is separate."""

import argparse
import json
import os
import platform
import shutil
import sys
from pathlib import Path

from development import write_fixture
from freeze import BASE, ENGINE_SHA256, FILES, HERE, REPO, validate_candidate, validate_freeze, require_committed_freeze
from protocol import file_sha, require, write_json

sys.path.insert(0, str(REPO / "tools/local-bridge"))
from local_delivery import Delivery


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--ollama", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--input", type=Path, help="External sealed independent input-only directory")
    parser.add_argument("--published-commit", help="Published commit containing the frozen harness")
    parser.add_argument("--wall-seconds", type=int, default=7200)
    args = parser.parse_args()
    exe, workspace = args.exe.resolve(), args.work.resolve()
    installed = Path.home() / "AppData" / "Local" / "BCEStudio"
    require(os.name == "nt" and not workspace.is_relative_to(REPO)
            and not workspace.is_relative_to(installed.resolve()), "Use independent Windows scratch")
    require(file_sha(exe) == ENGINE_SHA256, "Qualified MB2 executable differs")
    require((args.ollama is None) == (args.cache is None), "Specify both existing local model inputs")
    if args.input:
        require(args.published_commit is not None, "Independent input requires a published freeze")
        require_committed_freeze(args.published_commit)
    require(1 <= args.wall_seconds <= 7200, "Frozen wall budget")
    freeze_sha = validate_freeze()
    validate_candidate()
    delivery = Delivery("BCL-MB4", BASE, workspace, workspace)
    print(f"Local evidence: {delivery.work}", flush=True)
    report = {"scope": "INDEPENDENT_INPUTS" if args.input else "DEVELOPMENT",
              "candidate": ENGINE_SHA256, "freeze_sha256": freeze_sha, "host": platform.platform()}
    try:
        delivery.acquire("AcoBenny/BCE-Studio", "research/bce-cognitive-lab", [REPO], True)
        validate_candidate(delivery.checkout)
        research = delivery.checkout / "research/bce-executable-memory"
        bench = research / "BCL-MB4"
        for name in (*FILES, "FREEZE.json"):
            shutil.copyfile(HERE / name, bench / name)
        require(validate_freeze(bench) == freeze_sha, "Staged harness differs")
        temporary = delivery.work / "tmp"
        temporary.mkdir()
        env = dict(os.environ, TEMP=str(temporary), TMP=str(temporary), TMPDIR=str(temporary),
                   PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        generated, _ = delivery.command("r2-generate", [sys.executable, "-B", "BCE-022-R2/prepare_r2.py"],
                                        cwd=research, env=env)
        require(json.loads(generated.read_bytes()) == json.loads((research / "BCE-022-R2/generated.json").read_bytes()),
                "Pinned R2 generation mismatch")
        output = delivery.work / "run"
        if not args.input:
            packet, reviewer = delivery.work / "input-only", delivery.work / "reviewer-only"
            write_fixture(packet, reviewer, freeze_sha)
            delivery.command("mb4-controls", [sys.executable, "-B", bench / "test_mb4.py"],
                             cwd=research, env=env, timeout=160)
        else:
            packet = args.input.resolve()
            require(not packet.is_relative_to(delivery.work), "Independent packet remains independently controlled")
        command = [sys.executable, "-B", "-u", bench / "runner.py", "--exe", exe, "--input", packet,
                   "--work", output, "--mode", "INDEPENDENT" if args.input else "DEVELOPMENT",
                   "--wall-seconds", str(args.wall_seconds)]
        if args.ollama:
            command.extend(["--ollama", args.ollama.resolve(), "--cache", args.cache.resolve()])
        delivery.command("mb4-run", command, cwd=research, env=env, timeout=args.wall_seconds + 180)
        if not args.input:
            delivery.command("mb4-score", [sys.executable, "-B", bench / "score.py", "--run", output,
                             "--input", packet, "--gold", reviewer / "gold.jsonl",
                             "--out", delivery.work / "score.local.json"], cwd=reviewer, env=env, timeout=150)
    except (OSError, RuntimeError, ValueError) as err:
        report["blocked"] = str(err)
    finally:
        for index, row in enumerate(delivery.records, 1):
            file = delivery.work / f"{index:02d}-{row['step']}.log"
            if file.is_file():
                row["log_sha256"] = file_sha(file)
        report["steps"] = delivery.records
        write_json(delivery.work / "qualification.local.json", report)
        print(json.dumps(report), flush=True)
    return 2 if "blocked" in report else 0


if __name__ == "__main__":
    sys.exit(main())

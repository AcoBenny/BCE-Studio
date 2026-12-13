"""Stage an exact offline Local Bridge checkout and execute the MB5 Mega Batch."""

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
RESEARCH = Path("research/bce-executable-memory")
CHECKPOINT = "af1f1160bee507fcbf250ab10051e25efcd70314"
MB4_FREEZE = "44dc1106eb7fbc86d410e6ce02576c0d0759c9518f52892f0a36bbcc047a2b5a"
MODEL_MANIFEST = "31d9857b5705086d352d4d6db04e86c5d0f6a2b5d59a4dc7ce5cdb271ccf9141"
FILES = ("common.py", "mb5_adaptive.py", "controls.py", "ablation.py", "history_pack.py", "archive_checks.py", "batch.py")
sys.path.insert(0, str(HERE.parent / "BCL-MB4"))
from freeze import ENGINE_SHA256, validate_candidate, validate_freeze
from protocol import file_sha, require, write_json
sys.path.insert(0, str(REPO / "tools/local-bridge"))
from local_delivery import Delivery


def protect(repo):
    subprocess.run(["git", "-C", str(repo), "diff", "--exit-code", CHECKPOINT, "--", ".",
                    ":(exclude)research/bce-executable-memory/BCL-MB5"], check=True)
    validate_candidate(repo)
    require(validate_freeze(repo / RESEARCH / "BCL-MB4") == MB4_FREEZE, "MB4 frozen scaffold changed")


def main(args):
    installed = Path.home() / "AppData" / "Local" / "BCEStudio"
    require(os.name == "nt" and args.work.parent.is_dir() and not args.work.is_relative_to(REPO)
            and not args.work.is_relative_to(installed.resolve()), "Independent Windows workspace required")
    require(shutil.disk_usage(args.work.parent).free >= 5 * 1024**3, "Insufficient disposable disk")
    require(args.engine.is_file() and file_sha(args.engine) == ENGINE_SHA256, "Qualified Rust executable required")
    protect(REPO)
    have_model = (args.ollama is not None and args.ollama.is_file() and args.cache is not None
                  and (args.cache / "manifests/registry.ollama.ai/library/qwen3/4b").is_file()
                  and file_sha(args.cache / "manifests/registry.ollama.ai/library/qwen3/4b") == MODEL_MANIFEST)
    d = Delivery("BCL-MB5", CHECKPOINT, args.work, args.work)
    print(f"MB5_WORK={d.work}", flush=True)
    files = {name: file_sha(HERE / name) for name in (*FILES, "qualify.py")}
    receipt = {"preflight": {"windows": platform.platform(), "source": CHECKPOINT, "mb4_freeze": MB4_FREEZE,
                             "engine": ENGINE_SHA256, "pinned_model_cache_present": have_model},
               "harness_sha256": files}
    try:
        d.acquire("AcoBenny/BCE-Studio", "research/bce-cognitive-lab", [REPO], True)
        protect(d.checkout)
        research = d.checkout / RESEARCH
        bench = research / "BCL-MB5"
        for name in FILES:
            shutil.copyfile(HERE / name, bench / name)
            require(file_sha(bench / name) == files[name], "Staged MB5 harness differs")
        temp = d.work / "tmp"
        temp.mkdir()
        env = dict(os.environ, TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp), PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        generated, _ = d.command("r2-generate", [sys.executable, "-B", "BCE-022-R2/prepare_r2.py"], cwd=research, env=env)
        require(json.loads(generated.read_bytes()) == json.loads((research / "BCE-022-R2/generated.json").read_bytes()),
                "Frozen R2 generation mismatch")
        command = [sys.executable, "-B", "-u", bench / "batch.py", "--engine", args.engine,
                   "--work", d.work / "batch", "--seconds", str(args.seconds), "--scope", args.scope]
        if have_model:
            command.extend(["--ollama", args.ollama, "--cache", args.cache])
        d.command("mb5-mega-batch", command, cwd=research, env=env, timeout=args.seconds + 50, allowed=(0, 1))
        protect(d.checkout)
        protect(REPO)
        receipt["protected_paths_after"] = "PASS"
    finally:
        for i, record in enumerate(d.records, 1):
            log = d.work / f"{i:02d}-{record['step']}.log"
            if log.is_file():
                record["log_sha256"] = file_sha(log)
        receipt["steps"] = d.records
        write_json(d.work / "qualification.local.json", receipt)
    return int(any(record["status"] != "PASS" for record in d.records))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "engine", "ollama", "cache"):
        parser.add_argument("--" + key, type=lambda s: Path(s).resolve(), required=key in ("work", "engine"))
    parser.add_argument("--seconds", type=int, default=3600)
    parser.add_argument("--scope", choices=("all", "native-repair", "a-repair"), default="all")
    args = parser.parse_args()
    if (not 1 <= args.seconds <= 3600 or (args.ollama is None) != (args.cache is None)
            or args.scope != "all" and args.ollama is not None):
        parser.error("Choose at most 3600 seconds and supply both existing model components or neither")
    raise SystemExit(main(args))

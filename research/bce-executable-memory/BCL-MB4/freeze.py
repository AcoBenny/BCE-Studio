"""Freeze the MB4 protocol files and the exact MB3 candidate lineage."""

import argparse
import subprocess
from pathlib import Path

from protocol import VERSION, file_sha, json_file, require, write_json

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CANDIDATE = "435db2dc3c167d85fc8a89e52cc044a6ef0fe296"
BASE = "0c6d7bf713085804a0dcd6728595e8be2c30f6ad"
ENGINE_SHA256 = "e705dd71898e18f2469b4b1479d35e385ab91e5fb2801660a71c2356633d6b10"
FILES = ("protocol.py", "adapters.py", "model.py", "runner.py", "score.py", "review_packet.py",
         "freeze.py", "rubric.json", "development.py", "qualify.py", "test_mb4.py")
ANCHORS = {
    "BCL-MB3/RESULTS_WINDOWS.json": "00ede578e5108bf451eb8197fb58b0227a05853f",
    "BCL-MB3/transfer.py": "932458e38ea8984eb5a1ee1f9621d0c0b76545c5",
    "BCL-MB3/coordinator.py": "a0fc18050656610d628c56ffda4653e15c6db494",
    "BCL-MB3/qwen.py": "b45aa747cae400a22ed9a32839ebdc6ed242cad3",
    "BCL-MB3/catalog.py": "396aa8b1e4524f2fe72e2da7bc26bc44a2d53484",
}


def frozen_values(folder):
    return {"schema_version": VERSION, "candidate_commit": CANDIDATE, "design_checkpoint": BASE,
            "engine_sha256": ENGINE_SHA256, "candidate_git_blobs": ANCHORS,
            "files_sha256": {name: file_sha(folder / name) for name in FILES}}


def validate_candidate(repo=REPO):
    for name, anchor in ANCHORS.items():
        path = "research/bce-executable-memory/" + name
        blob = subprocess.check_output(["git", "-C", str(repo), "rev-parse", CANDIDATE + ":" + path],
                                       text=True).strip()
        observed = subprocess.check_output(["git", "-C", str(repo), "hash-object", "--no-filters", path],
                                           text=True).strip()
        require(blob == observed == anchor, "Protected MB3 candidate bytes differ")


def validate_freeze(folder=HERE):
    freeze_path = folder / "FREEZE.json"
    require(json_file(freeze_path, 65536) == frozen_values(folder), "The MB4 harness differs from its freeze")
    return file_sha(freeze_path)


def require_committed_freeze(commit):
    import re
    from protocol import sha

    require(re.fullmatch(r"[a-f0-9]{40}", commit) is not None, "Exact published commit required")
    relative = "research/bce-executable-memory/BCL-MB4/FREEZE.json"
    contents = subprocess.check_output(["git", "-C", str(REPO), "show", f"{commit}:{relative}"])
    require(sha(contents) == validate_freeze(), "Supplied commit does not contain this freeze")
    subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", BASE, commit], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Write a new freeze once")
    args = parser.parse_args()
    validate_candidate()
    if args.write:
        write_json(HERE / "FREEZE.json", frozen_values(HERE))
    print(validate_freeze())


if __name__ == "__main__":
    main()

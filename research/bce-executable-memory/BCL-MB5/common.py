"""Shared tools for the isolated Windows MB5 experiments."""

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for section in ("BCL-MB4", "BCL-MB3"):
    sys.path.insert(0, str(ROOT / section))

from coordinator import (B, C, S, P, ENGINE_SHA256, VERIFIER, QUERY_BUDGET, Lab,
                         FixedRuntime, digest, initialize)
from native_registry import check_snapshot
from protocol import canonical, file_sha, require, sha, write_json
from transfer import measure, seed

CHECKPOINT = "af1f1160bee507fcbf250ab10051e25efcd70314"
MB4 = "2f178b92687ea1d22a9a7561af924401f84235c1"
MB4_FREEZE = "44dc1106eb7fbc86d410e6ce02576c0d0759c9518f52892f0a36bbcc047a2b5a"
MODEL_MANIFEST = "31d9857b5705086d352d4d6db04e86c5d0f6a2b5d59a4dc7ce5cdb271ccf9141"


def millis(start):
    return round((time.monotonic() - start) * 1000, 3)


def identity(lab):
    revision, db, manifest = lab.open()
    return {"revision": revision, "db": file_sha(db), "sources": digest(manifest["sources"]),
            "cells": digest(B.read_cells(db, S.SC)), "ledger": digest(manifest["learning"])}


def typed(lab, goal, status, matches=()):
    answer = lab.query(goal)
    if answer["status"] != status or sorted(answer["matches"]) != sorted(matches):
        return False
    require(answer["verified"] is (status == "OK"), "Typed verification authority")
    if status == "OK":
        _, db, manifest = lab.open()
        proof = [{k: v for k, v in node.items() if k != "source"} for node in answer["proof"]]
        B.verify({"status": "OK", "goal": goal, "matches": answer["matches"],
                  "proof": proof, "learned": None}, goal, B.read_cells(db, S.SC))
        require(all(manifest["sources"].get(node["cell"]) == node["source"] for node in answer["proof"]),
                "Unbound proof provenance")
    return True


def fixture_body(lab, body):
    """Authorized setup fixture for the exact contrary path, never a learner API."""
    revision, db, manifest = lab.open()
    known = B.read_cells(db, S.SC)
    with tempfile.TemporaryDirectory(dir=lab.path) as temporary:
        stage = Path(temporary) / "store.db"
        shutil.copyfile(db, stage)
        cell = FixedRuntime(lab.native_exe, stage, S.SC).add(body)
        require(cell not in known and P.validate_snapshot(stage) == {**known, cell: body},
                "Fixture delta changed")
        lab.publish(stage, {**manifest["sources"], cell: "MB5 explicit contrary test fixture"}, revision)
        return cell


def fresh_readback(exe, path, goal):
    import json

    program = ("import json,sys; from common import Lab,identity;"
               "\nwith Lab(sys.argv[1],sys.argv[2]) as lab:"
               "\n r=lab.query(json.loads(sys.argv[3]));"
               "\n print(json.dumps({'identity':identity(lab),"
               "'status':r['status'],'matches':r['matches'],'proof':r['proof'],'verified':r['verified']}))")
    result = subprocess.run([sys.executable, "-B", "-c", program, str(path), str(exe), canonical(goal).decode()],
                            cwd=HERE, capture_output=True, check=True, timeout=60, encoding="utf-8")
    return json.loads(result.stdout)


class Controls:
    def __init__(self):
        self.rows = []

    def check(self, name, actual, *, evidence=None):
        self.rows.append({"control": name, "status": "PASS" if actual else "FAIL", "evidence": evidence})
        require(actual, f"Control failed: {name}")

    def deny(self, name, lab, operation, reason=None):
        before = identity(lab)
        try:
            operation()
        except (ValueError, S.Hold) as err:
            self.check(name, identity(lab) == before and (reason is None or reason in str(err)),
                       evidence={"reason": str(err), "db_sources_revision_unchanged": identity(lab) == before})
        else:
            self.check(name, False, evidence={"db_sources_revision_unchanged": identity(lab) == before})

    def report(self):
        return {"passed": sum(row["status"] == "PASS" for row in self.rows), "controls": self.rows}

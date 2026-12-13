"""Reconcile MB5 C evidence and test only the changed conflict/contrary path."""

import ast
import json
import shutil
import sys
from pathlib import Path

from mb6_native import B, S, Lab, RESEARCH, binding, canonical, digest, file_sha, initialize, require, sha

MB5 = RESEARCH / "BCL-MB5"
sys.path.insert(0, str(MB5))
from mb5_adaptive import Adaptive, Reviewed, revalidate
from common import C, Controls, fixture_body, seed
from controls import LimitedLab, current_source
from normalizer import normalize

PRIMARY = "20261213T210913Z-2940640a"
FINAL = "20261213T211440Z-cd890eac"
PINNED_DEPS = ("BCL-MB3/catalog.py", "BCL-MB3/coordinator.py", "BCL-MB3/normalizer.py",
               "BCL-MB2/native_registry.py", "BCL-MB4/model.py", "BCL-MB4/protocol.py",
               "BCE-012/bridge.py", "BCE-013/compiler.py", "BCE-017/studio.py", "BCE-021/plasticity.py",
               "BCE-022-R2/adapter_r2.py", "BCE-022-R2/session_r2.py", "BCE-022-R2/generated.json")


def functions(source):
    results = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            results[node.name] = ast.dump(node)
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    results[f"{node.name}.{item.name}"] = ast.dump(item)
    return results


def changes(old, new):
    a, b = functions(old), functions(new)
    return sorted(key for key in a.keys() | b.keys() if a.get(key) != b.get(key))


def recovered_launcher(current):
    """Reconstruct the initial launcher from the reversible later repair-only diff."""
    data = current.decode()
    data = data.replace(', "--scope", args.scope]', ']')
    data = data.replace('    parser.add_argument("--scope", choices=("all", "native-repair", "a-repair"), default="all")\n', '')
    data = data.replace('    if (not 1 <= args.seconds <= 3600 or (args.ollama is None) != (args.cache is None)\n'
                        '            or args.scope != "all" and args.ollama is not None):',
                        '    if not 1 <= args.seconds <= 3600 or (args.ollama is None) != (args.cache is None):')
    return data.encode()


def lineage(engine, work, prior, controls):
    public = json.loads((MB5 / "RESULTS_WINDOWS.json").read_bytes())
    old_attempt = next(row for row in public["attempts"] if row["run_id"] == PRIMARY)
    final_attempt = next(row for row in public["attempts"] if row["run_id"] == FINAL)
    old_research = prior / "source/research/bce-executable-memory"
    original = old_research / "BCL-MB5"
    require(original.is_dir(), "Original local C source receipts unavailable")
    receipt = json.loads((prior / "qualification.local.json").read_bytes())
    require(receipt["harness_sha256"] == old_attempt["harness_sha256"], "Original campaign receipt differs")
    verified = {}
    source = {}
    for name, old_sha in old_attempt["harness_sha256"].items():
        final_file = (MB5 / name).read_bytes()
        reconstruction = recovered_launcher(final_file) if name == "qualify.py" else (original / name).read_bytes()
        require(sha(final_file) == final_attempt["harness_sha256"][name], "Published MB5 harness drift")
        require(sha(reconstruction) == old_sha, "Retained MB5 source differs from C evidence")
        verified[name] = {"c_run_sha256": old_sha, "final_sha256": sha(final_file), "unchanged": old_sha == sha(final_file),
                          "origin": "reconstructed and hash-checked" if name == "qualify.py" else "retained original"}
        source[name] = (reconstruction, final_file)
    changed_methods = {name: changes(*source[name]) for name in ("mb5_adaptive.py", "controls.py", "batch.py", "qualify.py")}
    require(changed_methods["mb5_adaptive.py"] == ["Adaptive.diagnose", "competing_facts"]
            and changed_methods["controls.py"] == ["failure_controls"], "Additional C code changed")
    # Exact C mapping is based on the one source-level replacement in the conflict/contrary arm.
    old_lines, new_lines = (item.decode() for item in source["mb5_adaptive.py"])
    start = new_lines.index("\ndef competing_facts(")
    end = new_lines.index("\ndef fact_witness(", start)
    rebuilt = new_lines[:start] + new_lines[end:]
    rebuilt = rebuilt.replace('            competing = competing_facts(active, goal, status)',
                              '            competing = sorted(cell for cell, body in active.items() if body["kind"] == "fact"\n'
                              '                               and body["atom"][0].lstrip("!") == goal[0] and body["atom"][1] == goal[1])')
    require(rebuilt == old_lines, "Changed diagnostic code exceeds competing-evidence branch")
    dep_hashes = {name: file_sha(RESEARCH / name) for name in PINNED_DEPS}
    require(all(file_sha(old_research / name) == value for name, value in dep_hashes.items()),
            "Protected C dependency drift")
    require(Path(sys.modules["mb5_adaptive"].__file__).resolve().parent == MB5
            and Path(sys.modules["controls"].__file__).resolve().parent == MB5, "MB5 import identity")
    work.mkdir()

    conflict_source = current_source("lineage", 875)
    goal = ["current", "mb5_lineage", "?v"]
    with LimitedLab(initialize(work / "conflict"), engine) as lab:
        seed(lab, [["current", "mb5_lineage", "2"], ["current", "mb5_lineage", "3"]])
        before = binding(lab)[0]
        run = Adaptive(lab, (conflict_source,), owner_fixture_scope=True)
        state = run.diagnose(goal, conflict_source.id)
        expected = sorted(digest(S.clean_fact(["current", "mb5_lineage", value])) for value in ("2", "3"))
        controls.check("changed conflict branch binds exact competing sources and refuses admission",
                       state["status"] == "CONFLICT" and state["next_action"] == "RECONCILE"
                       and state["competing_evidence"] == expected and state["candidate_source"] is None)
        document = canonical({"kind": "fact", "predicate": "current", "entity": "mb5_lineage",
                              "value": "875", "unit": "mA", "left": "", "right": "", "op": ""})
        controls.deny("changed conflict path cannot prepare a grant", lab,
                      lambda: run.prepare(state, conflict_source.id, document), "unissued")
        controls.check("changed conflict path preserved exact native revision", binding(lab)[0] == before)
    with LimitedLab(initialize(work / "contrary"), engine) as lab:
        cell = fixture_body(lab, C.fact("!edge", "mb6_counter", "mb6_other"))
        target = ["edge", "mb6_counter", "mb6_other"]
        before = binding(lab)[0]
        state = Adaptive(lab).diagnose(target)
        controls.check("changed contrary path binds explicit opposing fact and stays read-only",
                       state["status"] == "REFUTED" and state["competing_evidence"] == [cell]
                       and state["candidate_source"] is None and binding(lab)[0] == before)

    raw_path = prior / "batch/model/hybrid-001.local.json"
    raw_sha = file_sha(raw_path)
    require(raw_sha == public["local_receipt_sha256"]["local_qwen_response"], "Retained model response differs")
    actual = json.loads(raw_path.read_bytes())
    raw = actual["message"]["content"].encode()
    model = public["phases"]["C1"]["model_extraction"]
    require(sha(raw) == model["raw_sha256"] and actual["prompt_eval_count"] == model["tokens"]["prompt"]
            and actual["eval_count"] == model["tokens"]["output"] and actual["model"] == public["local_cpu_model"]["model"]
            and actual["done_reason"] == model["done_reason"], "Actual C extraction receipt does not bind")
    stored = prior / "batch/c/novel"
    require(not (stored / "writer.lock").exists(), "Retained novel source workspace is active")
    copy = work / "c1-readback"
    shutil.copytree(stored, copy)
    with Lab(copy, engine) as lab:
        identity, _, manifest, _ = binding(lab)
        model_row = next(row for row in manifest["learning"] if row.get("source") == "mb5-model")
        source_receipt = current_source("model", 875).record()
        require(model_row["overlay"] == source_receipt and model_row["raw_sha256"] == sha(raw)
                and model_row["acquisition"]["raw_sha256"] == sha(raw)
                and normalize(raw, "A")["body"] == model_row["body"], "Retained response or authorization changed")
        controls.check("original extraction, reviewed contract and retained revision verified without inference",
                       any(row["active"] and row["cell_id"] == model_row["cell_id"] for row in revalidate(lab))
                       and binding(lab)[0] == identity)
    return {"status": "PASS_TARGETED_DEVELOPMENT", "historical_c1_controls": 29, "historical_c2_controls": 6,
            "changed_files": [name for name, row in verified.items() if not row["unchanged"]],
            "harness_hashes": verified, "changed_methods": changed_methods, "verified_dependency_sha256": dep_hashes,
            "affected": ["conflict evidence", "explicit contrary evidence"],
            "reused": ["source scope and normalization", "exact and one-use grant", "native admission and witness",
                       "post-publication revalidation", "restart/revoke/restore", "stale and dependency revocation",
                       "interruption and rejection", "guarded rule structural equality and denominator rejection"],
            "retained_model_receipt_sha256": raw_sha, "model_requests": 0, "independent_acceptance": "HOLD"}

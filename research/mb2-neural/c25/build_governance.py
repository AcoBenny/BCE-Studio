"""B03 source-only gates for a future separately authorized C25 candidate.

No runner, subprocess build, network, publish, merge, or release path.
Historical assembly remains available as historical evidence, not release authority.
"""
import json
from pathlib import Path
import re
import subprocess

import install_core as core
import assembly

REPOSITORY = "AcoBenny/BCE-Studio"
BRANCH = "development/bce-llm-converter"
INPUTS = frozenset(("python", "numpy", "pyinstaller", "blas", "vcruntime", "tk",
                    "r2-admission", "license-review"))
GATES = frozenset(("reference", "arena", "installer", "native-windows", "dependencies", "custody"))


def read_review(raw, expected, schema, fields):
    core.require(type(raw) is bytes and 0 < len(raw) <= core.MAX_MANIFEST and
                 core.sha(expected) and core.digest(raw) == expected, "external review digest required")
    obj = json.loads(raw)
    core.require(type(obj) is dict and set(obj) == fields | {"schema"} and
                 obj["schema"] == schema and core.canonical(obj) == raw, "review schema")
    return obj


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.DEVNULL)


def verify_plan(repo, inputs, raw, expected):
    """External digest is a trust input, never computed from observed files as approval."""
    repo, inputs = core.safe_dir(repo), core.safe_dir(inputs)
    core.require(not inputs.is_relative_to(repo) and not repo.is_relative_to(inputs),
                 "external inputs must be separate from source")
    plan = read_review(raw, expected, "BCE-B03-BUILD-PLAN-1",
                       {"repository", "branch", "source_commit", "event", "run_attempt", "version", "inputs"})
    commit = plan["source_commit"]
    core.require(plan["repository"] == REPOSITORY and plan["branch"] == BRANCH and
                 plan["event"] == "workflow_dispatch" and type(plan["run_attempt"]) is int and
                 plan["run_attempt"] == 1 and type(commit) is str and
                 re.fullmatch(r"[a-f0-9]{40}", commit), "dispatch/branch/source restriction")
    core.version(plan["version"])
    core.require(git(repo, "branch", "--show-current").decode().strip() == BRANCH and
                 git(repo, "rev-parse", "HEAD").decode().strip() == commit and
                 not git(repo, "status", "--porcelain=v1", "--untracked-files=all"),
                 "source checkout is not the clean reviewed commit")
    rows = plan["inputs"]
    core.require(type(rows) is dict and set(rows) == INPUTS, "exact reviewed input roles required")
    paths = {}
    seen = set()
    for role, row in rows.items():
        core.require(type(row) is dict and set(row) == {"path", "bytes", "sha256", "version"} and
                     type(row["bytes"]) is int and row["bytes"] > 0 and core.sha(row["sha256"]) and
                     type(row["version"]) is str and bool(row["version"].strip()), "input identity")
        relative = core.relpath(row["path"])
        key = relative.as_posix().casefold()
        core.require(key not in seen, "duplicate input path")
        seen.add(key)
        path = inputs/relative
        core.safe_dir(path.parent)
        core.require(core.file_hash(path) == (row["bytes"], row["sha256"]), "external input mismatch: "+role)
        paths[role] = path
    core.require(re.fullmatch(r"3\.12\.\d+", rows["python"]["version"]) and
                 rows["numpy"]["version"] == "2.2.6" and rows["pyinstaller"]["version"] == "6.16.0",
                 "C25 historical toolchain pins; changes require separate review")
    return plan, paths


def reviewed_recipe(repo, inputs, output, plan_raw, expected_plan):
    """Return inert existing C25 recipe only after clean source and external pins match."""
    plan, paths = verify_plan(repo, inputs, plan_raw, expected_plan)
    output = Path(output).absolute()
    core.safe_dir(output.parent)
    for root in (Path(repo).absolute(), Path(inputs).absolute()):
        core.require(not output.is_relative_to(root) and not root.is_relative_to(output), "output overlap")
    core.require(not output.exists() and not output.is_symlink(), "new output required")
    return {"status": "REVIEWED_PLAN_ONLY_NOT_RUN", "plan_sha256": expected_plan,
            "source_commit": plan["source_commit"], "recipe": assembly.recipe(repo, output, paths["python"])}


def verify_evidence(root, raw, expected, plan, plan_sha, inventory_sha, wrapper_sha):
    root = core.safe_dir(root)
    obj = read_review(raw, expected, "BCE-B03-REVIEWED-BUILD-1",
                      {"plan_sha256", "source_commit", "inventory_sha256", "wrapper_sha256", "gates"})
    core.require(obj["plan_sha256"] == plan_sha and obj["source_commit"] == plan["source_commit"]
                 and core.sha(inventory_sha) and core.sha(wrapper_sha) and
                 obj["inventory_sha256"] == inventory_sha and obj["wrapper_sha256"] == wrapper_sha,
                 "evidence not bound to reviewed plan and outputs")
    gates = obj["gates"]
    core.require(type(gates) is dict and set(gates) == GATES, "required gate evidence missing")
    seen = set()
    for gate, row in gates.items():
        core.require(type(row) is dict and set(row) == {"exit_code", "path", "bytes", "evidence_sha256"} and
                     type(row["exit_code"]) is int and row["exit_code"] == 0 and
                     type(row["bytes"]) is int and 0 < row["bytes"] <= core.MAX_MANIFEST and
                     core.sha(row["evidence_sha256"]), "failed or unverified gate: "+gate)
        relative = core.relpath(row["path"])
        key = relative.as_posix().casefold()
        core.require(key not in seen, "duplicate gate evidence")
        seen.add(key)
        path = root/relative
        core.safe_dir(path.parent)
        core.require(core.file_hash(path) == (row["bytes"], row["evidence_sha256"]),
                     "gate evidence bytes mismatch: "+gate)
    return obj


def reviewed_assemble(repo, inputs, plan_raw, expected_plan, evidence_root, evidence_raw, expected_evidence,
                       payload, wrapper, inventory_raw, inventory_sha, wrapper_sha, out):
    """Future explicit handoff to existing C25 assembly, not executed in B03.

    Independent reviewers supply plan and evidence digests; this checks bindings,
    not their authenticity/review substance or a claim of Stable certification.
    """
    plan, _ = verify_plan(repo, inputs, plan_raw, expected_plan)
    verify_evidence(evidence_root, evidence_raw, expected_evidence, plan, expected_plan, inventory_sha, wrapper_sha)
    out = Path(out).absolute()
    for root in (Path(repo).absolute(), Path(inputs).absolute(), Path(evidence_root).absolute()):
        core.require(not out.is_relative_to(root) and not root.is_relative_to(out), "candidate output overlap")
    return assembly.assemble(payload, wrapper, inventory_raw, inventory_sha, wrapper_sha,
                             plan["version"], plan["source_commit"], out)

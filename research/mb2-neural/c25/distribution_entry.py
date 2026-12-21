"""B03 reviewed, prebuilt distribution entry. No build, download or release.

The only workflow specification is an inert .yml.in outside .github/workflows.
No local/automatic dispatch simulation is exposed by the CLI.
"""
import argparse
import os
from pathlib import Path
import re
import sys
import subprocess

import assembly
import build_governance as gov
import install_core as core

WORKFLOW = ".github/workflows/bce-b03-reviewed-distribution.yml"
REF = "refs/heads/" + gov.BRANCH
CHECKOUT = "11bd71901bbe5b1630ceea73d27597364c9af683"
STATUS = "EXPERIMENTAL_HOLD_REFERENCE"
STAGED = {"plan.json", "evidence.json", "provenance.json", "inventory.json",
          "inputs", "evidence", "payload", assembly.WRAPPER}
APPROVALS = {"plan_sha256": "BCE_B03_APPROVED_PLAN_SHA256",
             "evidence_sha256": "BCE_B03_APPROVED_EVIDENCE_SHA256",
             "provenance_sha256": "BCE_B03_APPROVED_PROVENANCE_SHA256",
             "gate_python_sha256": "BCE_B03_GATE_PYTHON_SHA256"}


def dispatch(env):
    """Match actual runner-provided context, not a self-declared plan event."""
    required = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": gov.REPOSITORY,
                "GITHUB_REF": REF, "GITHUB_EVENT_NAME": "workflow_dispatch",
                "GITHUB_RUN_ATTEMPT": "1", "RUNNER_OS": "Windows", "RUNNER_ARCH": "X64",
                "GITHUB_WORKFLOW_REF": gov.REPOSITORY + "/" + WORKFLOW + "@" + REF}
    core.require(all(env.get(k) == v for k, v in required.items()), "dispatch context refused")
    sha = env.get("GITHUB_SHA")
    core.require(type(sha) is str and re.fullmatch(r"[a-f0-9]{40}", sha) and
                 env.get("GITHUB_WORKFLOW_SHA") == sha, "workflow/source commit mismatch")
    run_id = env.get("GITHUB_RUN_ID")
    core.require(type(run_id) is str and re.fullmatch(r"[1-9][0-9]{0,19}", run_id), "run identity")
    return {"repository": gov.REPOSITORY, "ref": REF, "source_commit": sha,
            "event": "workflow_dispatch", "run_id": run_id, "run_attempt": 1,
            "workflow_ref": required["GITHUB_WORKFLOW_REF"], "runner_os": "Windows",
            "runner_arch": "X64"}


def approvals(env):
    result = {k: env.get(v) for k, v in APPROVALS.items()}
    core.require(all(core.sha(x) for x in result.values()), "external approval digests required")
    return result


def read_limited(path):
    size = core.no_link(path).st_size
    core.require(0 < size <= core.MAX_MANIFEST, "metadata cap")
    with path.open("rb") as f:
        raw = f.read(core.MAX_MANIFEST + 1)
    core.require(len(raw) == size and core.no_link(path).st_size == size, "metadata changed")
    return raw


def verify_provenance(raw, approved, context):
    obj = gov.read_review(raw, approved["provenance_sha256"], "BCE-B03-PREBUILT-PROVENANCE-1",
                          {"repository", "branch", "source_commit", "plan_sha256", "evidence_sha256",
                           "inventory_sha256", "wrapper_sha256", "gate_python_sha256",
                           "producer", "checkout_action_sha", "scope"})
    core.require(obj["repository"] == gov.REPOSITORY and obj["branch"] == gov.BRANCH and
                 obj["source_commit"] == context["source_commit"] and obj["scope"] == STATUS and
                 obj["checkout_action_sha"] == CHECKOUT and
                 all(obj[k] == approved[k] for k in ("plan_sha256", "evidence_sha256", "gate_python_sha256")) and
                 all(core.sha(obj[k]) for k in ("inventory_sha256", "wrapper_sha256")),
                 "provenance not bound to approved source, inputs, evidence and outputs")
    p = obj["producer"]
    core.require(type(p) is dict and set(p) == {"kind", "id"} and
                 p["kind"] in ("WINDOWS_NATIVE_OFFLINE", "WINDOWS_GITHUB_ACTIONS") and
                 type(p["id"]) is str and re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", p["id"]),
                 "reviewed prebuilt producer identity required")
    return obj


def verify_gate_runtime(expected):
    # The protected runner prechecks this digest before starting Python; repeat
    # against the actual interpreter here. It is not a full runtime attestation.
    core.require(os.name == "nt" and sys.version_info[:2] == (3, 12) and
                 core.file_hash(Path(sys.executable))[1] == expected, "native gate Python identity")


def staged_root(repo, stage):
    repo, stage = core.safe_dir(repo), core.safe_dir(stage)
    core.require(not stage.is_relative_to(repo) and not repo.is_relative_to(stage),
                 "staging must be external to source")
    names = {p.name for p in stage.iterdir()}
    core.require(names in (STAGED, STAGED | {".b03-lease"}), "unexpected/consumed stage; preserve")
    if ".b03-lease" in names:
        core.require(core.no_link(stage/".b03-lease").st_size == 1, "invalid lease")
    for directory in ("inputs", "evidence", "payload"):
        core.safe_dir(stage/directory)
    for name in STAGED - {"inputs", "evidence", "payload"}:
        core.no_link(stage/name)
    return repo, stage


def verify_checkout(repo):
    # git status alone can hide skip-worktree/assume-unchanged and ignored
    # entries on a reused runner. Refuse rather than perform checkout cleanup.
    rows = [r for r in gov.git(repo, "ls-files", "-v", "-z").split(b"\0") if r]
    core.require(rows and all(r.startswith(b"H ") for r in rows), "nonordinary or hidden index entries")
    core.require(not gov.git(repo, "ls-files", "--others", "--ignored", "--exclude-standard", "-z"),
                 "ignored checkout entries; use dedicated clean source")


def reviewed_stage(repo, stage, context, approved):
    repo, stage = staged_root(repo, stage)
    raw = {name: read_limited(stage/(name+".json"))
           for name in ("plan", "evidence", "provenance", "inventory")}
    provenance = verify_provenance(raw["provenance"], approved, context)
    # Bind external approvals before treating inspected bytes as valid inputs.
    plan = gov.read_review(raw["plan"], approved["plan_sha256"], "BCE-B03-BUILD-PLAN-1",
                           {"repository", "branch", "source_commit", "event", "run_attempt", "version", "inputs"})
    core.require(plan["source_commit"] == context["source_commit"], "plan/dispatch commit mismatch")
    core.require(core.digest(raw["evidence"]) == approved["evidence_sha256"] and
                 core.digest(raw["inventory"]) == provenance["inventory_sha256"] and
                 core.file_hash(stage/assembly.WRAPPER)[1] == provenance["wrapper_sha256"],
                 "reviewed stage bytes mismatch")
    return repo, stage, raw, plan, provenance


def execute(repo, stage, env, *, assemble_reviewed=False):
    """Validate existing reviewed inputs, then optionally compose exactly once.

    No build or network. A readback receipt is custody evidence, not release
    admission; external approvals and protected runner configuration are required.
    """
    context, approved = dispatch(env), approvals(env)
    verify_gate_runtime(approved["gate_python_sha256"])
    repo, stage, raw, plan, provenance = reviewed_stage(repo, stage, context, approved)
    verify_checkout(repo)
    if not assemble_reviewed:
        verified, _ = gov.verify_plan(repo, stage/"inputs", raw["plan"], approved["plan_sha256"])
        gov.verify_evidence(stage/"evidence", raw["evidence"], approved["evidence_sha256"],
                            verified, approved["plan_sha256"], provenance["inventory_sha256"],
                            provenance["wrapper_sha256"])
        manifest = assembly.verify_payload(stage/"payload", raw["inventory"],
                                           provenance["inventory_sha256"], verified["version"])
        return {"status": "REVIEWED_STAGE_ONLY_NOT_RUN", "scope": STATUS,
                "source_commit": context["source_commit"], "manifest_sha256": core.digest(manifest)}
    # Serialize cooperating approved entrypoints on the external staging root.
    # Preserve the persistent lease and any interrupted candidate; never clean up.
    with core.lease(stage/".b03-lease"):
        repo, stage, raw, plan, provenance = reviewed_stage(repo, stage, context, approved)
        candidate = stage/"candidate"
        sha = gov.reviewed_assemble(repo, stage/"inputs", raw["plan"], approved["plan_sha256"],
            stage/"evidence", raw["evidence"], approved["evidence_sha256"], stage/"payload",
            stage/assembly.WRAPPER, raw["inventory"], provenance["inventory_sha256"],
            provenance["wrapper_sha256"], candidate)
        obj, manifest = assembly.verify_candidate(candidate, sha)
        core.require(core.sha(sha) and obj["source_commit"] == context["source_commit"] and
                     obj["status"] == STATUS and obj["version"] == plan["version"] and
                     obj["inventory_sha256"] == provenance["inventory_sha256"] and
                     obj["wrapper_sha256"] == provenance["wrapper_sha256"] and
                     obj["manifest_sha256"] == core.digest(manifest), "candidate readback mismatch")
        receipt = {"schema": "BCE-B03-DISTRIBUTION-CUSTODY-1", "status": STATUS,
                   "publication": "NOT_RELEASED", "context": context, "approved": approved,
                   "producer": provenance["producer"], "candidate_sha256": sha,
                   "inventory_sha256": obj["inventory_sha256"], "wrapper_sha256": obj["wrapper_sha256"],
                   "manifest_sha256": obj["manifest_sha256"]}
        core.write_new(stage/"distribution-receipt.json", core.canonical(receipt))
        return receipt


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", type=Path, required=True)
    choice = p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--check-only", action="store_true")
    choice.add_argument("--assemble-reviewed", action="store_true")
    args = p.parse_args(argv)
    try:
        core.require(args.stage.is_absolute() and ".." not in args.stage.parts, "explicit absolute stage")
        result = execute(Path(__file__).resolve().parents[3], args.stage, os.environ,
                         assemble_reviewed=args.assemble_reviewed)
        print(core.canonical(result).decode("ascii"), end="")
        return 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.CalledProcessError) as exc:
        print("B03 HOLD: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

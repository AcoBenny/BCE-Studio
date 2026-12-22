"""Experimental internal installed Arena qualification; not reviewed distribution."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
C25 = ROOT / "research/mb2-neural/c25"
sys.path.insert(0, str(C25))
import assembly
import install_core as core
import installer_cli as cli
from lifecycle import Lifecycle

BASE = "eff1ef3bb8c56d132be45b61873ae12e306d2e90"
VERSION = "1.0.0-wq04"
REF = "refs/heads/development/bce-llm-converter"

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

def context():
    wanted = {"GITHUB_REPOSITORY":"AcoBenny/BCE-Studio", "GITHUB_REF":REF,
              "GITHUB_EVENT_NAME":"push", "GITHUB_RUN_ATTEMPT":"1",
              "RUNNER_OS":"Windows", "RUNNER_ARCH":"X64"}
    core.require(os.name == "nt" and all(os.environ.get(k) == v for k,v in wanted.items()),
                 "native qualification context")
    sha = git("rev-parse","HEAD")
    core.require(sha == os.environ.get("GITHUB_SHA") and git("rev-parse","HEAD^") == BASE,
                 "qualification lineage")
    return sha

def attach_runtime(payload, runtime, lock, *, path_report=None):
    """Only copy receipt-owned verified bytes, with no test/model/data injection."""
    spec = json.loads(lock.read_bytes())
    lock_sha = core.file_hash(lock)[1]
    receipt = runtime/"receipt.json"
    r = json.loads(receipt.read_text(encoding="utf-8-sig"))
    core.require(r["schema"] == "BCE-ALPHA-RUNTIME-1" and r["lock_sha256"] == lock_sha, "runtime receipt")
    prefix = spec["python_key"] + "/"
    dest = payload/"runtime"
    # Report every non-admitted upstream filename before writing any runtime
    # bytes. These are public dependency members, never user paths.
    rejected = []
    for item in r["files"]:
        name = item["path"]
        try:
            core.require(name.startswith(prefix), "runtime inventory scope")
            core.relpath("runtime/" + name[len(prefix):])
        except ValueError as exc:
            rejected.append({"member": name, "reason": str(exc)})
    if path_report is not None:
        path_report.write_text(json.dumps({"rejected": rejected,"files":len(r["files"])},
                                          indent=2),encoding="utf-8")
    core.require(not rejected, "runtime filename admission refused; inspect runtime-paths.json")
    dest.mkdir()
    roles = {}
    seen = set()
    for item in r["files"]:
        name = item["path"]
        core.require(name.startswith(prefix) and name not in seen, "runtime inventory scope")
        seen.add(name)
        rel = name[len(prefix):]
        # All runtime files are subject to C25 path/model exclusions.
        path = core.relpath("runtime/"+rel)
        out = payload/path
        source = runtime/"python"/spec["python_key"]/Path(*path.parts[1:])
        core.safe_dir(source.parent)
        raw = source.read_bytes()
        core.require(core.file_hash(source) == (item["size"], item["sha256"]) and
                     (len(raw), core.digest(raw)) == (item["size"], item["sha256"]), "runtime pin mismatch")
        out.parent.mkdir(parents=True, exist_ok=True)
        core.write_new(out, raw)
        roles["runtime/"+rel] = "notice" if "license" in out.name.lower() or "notice" in out.name.lower() else "runtime"
    core.require("runtime/python.exe" in roles and "runtime/python312.dll" in roles and
                 any("multiarray" in p and p.endswith(".pyd") for p in roles), "runtime closure")
    provenance = {"schema":"BCE-ARENA-WQ-INTERNAL-1", "status":"EXPERIMENTAL_HOLD_REFERENCE",
                  "runtime_lock":spec, "lock_sha256":lock_sha, "runtime_receipt_sha256":core.file_hash(receipt)[1],
                  "source_commit":git("rev-parse","HEAD"), "release_review":"NOT_RUN",
                  "notice":"Private python-build-standalone runtime, not the historical CPython embeddable package. Upstream license files retained; independent distribution review not performed."}
    core.write_new(payload/"runtime-provenance.json", core.canonical(provenance))
    roles["runtime-provenance.json"] = "notice"
    return roles, provenance

def main():
    sha = context()
    base = Path(os.environ["RUNNER_TEMP"])/("bce-wq-"+os.environ["GITHUB_RUN_ID"])
    base.mkdir()
    evidence=base/"evidence"; evidence.mkdir()
    report={"schema":"BCE-WQ-INSTALLED-1","source_commit":sha,"parent":BASE,
            "WQ04":"EXE_HOLD", "WQ05":"NOT_RUN", "steps":{}, "physical":"NOT_RUN"}
    def save():
        (evidence/"qualification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    def step(name, f):
        t=time.monotonic()
        try:
            result=f()
            report["steps"][name]={"status":"PASS","seconds":round(time.monotonic()-t,3)}
            return result
        except BaseException as e:
            report["steps"][name]={"status":"FAIL","type":type(e).__name__,"detail":str(e)[:350]}
            raise
        finally:
            save()
    save()
    try:
        # Use the exact already qualified bootstrap; acquire only, no source replay.
        ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
        step("private_runtime",lambda:subprocess.run([str(ps),"-NoLogo","-NoProfile","-NonInteractive",
             "-ExecutionPolicy","Bypass","-File",str(ROOT/"app/alpha/bootstrap.ps1"),
             "-AcquireRuntimeOnly","-ApproveDependencyDownload"],check=True,timeout=600))
        lock=ROOT/"app/alpha/bootstrap-lock.json"
        runtime=ROOT/(".bce-alpha-runtime-"+core.file_hash(lock)[1][:16])
        payload=base/"prepared";payload.mkdir()
        roles=step("converter_layout",lambda:assembly.attach_arena_application(payload,ROOT,converter=True))
        roles.update(assembly.attach_arena_installer(payload))
        runtime_roles,provenance=step("runtime_inventory",lambda:attach_runtime(payload,runtime,lock,path_report=evidence/"runtime-paths.json"))
        roles.update(runtime_roles)
        raw=step("manifest",lambda:core.make_manifest(payload,VERSION,roles))
        manifest=base/"manifest.json";core.write_new(manifest,raw)
        expected=core.digest(raw);report["manifest_sha256"]=expected
        report["manifest_files"]=len(roles);report["provenance"]=provenance
        (evidence/"manifest.json").write_bytes(raw)
        root=base/"installed"; workspace=base/"workspace";workspace.mkdir()
        common=["--root",str(root),"--workspace",str(workspace),"--version",VERSION,"--digest",expected,
                "--python-rel","runtime/python.exe","--launcher-rel","app/launch.py",
                "--cli-rel","installer/installer_cli.py","--engine","reference"]
        def dispatch(action,*extra):
            core.require(cli.main([action,*common,*extra])==0,"installer dispatcher failed")
        step("setup_and_owned_shortcut",lambda:dispatch("setup","--source",str(payload),"--manifest",str(manifest)))
        step("verify",lambda:dispatch("verify"))
        import windows_shell
        record=windows_shell.read_record(root)
        core.require(record is not None and " center " in record["contract"]["arguments"],"converter shortcut dispatch")
        step("mapped_installed_center",lambda:dispatch("center-probe"))
        app=Lifecycle(root,workspace)
        scratch=base/"synthetic";scratch.mkdir()
        def e2e(installed):
            proc=subprocess.run([str(installed/"runtime/python.exe"),"-I","-B",str(ROOT/"app/alpha/installed_probe.py"),
                                 str(installed),str(workspace),str(scratch),str(evidence/"installed-e2e.json")],
                                 cwd=installed,timeout=500)
            return proc.returncode==0
        step("installed_converter_e2e",lambda:app.launch(VERSION,expected,e2e))
        result=json.loads((evidence/"installed-e2e.json").read_text(encoding="utf-8"))
        core.require(len(result["checks"])==29 and all(c["status"]=="PASS" for c in result["checks"]),
                     "installed diagnostic count")
        # Capture ownership-preserving uninstall after all processes exit.
        before={p.relative_to(workspace).as_posix():core.file_hash(p) for p in workspace.rglob("*") if p.is_file()}
        step("uninstall",lambda:dispatch("uninstall"))
        core.require(core.active(root) is None and not (root/"versions"/VERSION).exists()
                     and not os.path.lexists(record["contract"]["link"]), "installed files or shortcut remain")
        after={p.relative_to(workspace).as_posix():core.file_hash(p) for p in workspace.rglob("*") if p.is_file()}
        core.require(before==after and (workspace/"owner.txt").read_text()=="unchanged owner data","workspace modified")
        report["WQ04"]="INSTALLED_CONVERTER_PASS_EXE_HOLD"
        report["WQ05"]="INSTALLED_E2E_PASS"
        report["workspace_preserved"]=True
        return 0
    finally:
        save()

if __name__=="__main__":
    sys.exit(main())

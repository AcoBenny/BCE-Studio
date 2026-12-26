"""Arena offline package construction and scoped native lifecycle qualification.

Internal evidence only until distribution rights and independent gates are admitted.
Run only in the authorized ephemeral Windows Actions job.
"""
import json
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

from installed_qualification import ROOT, C25, attach_runtime, core, assembly, git
from windows_installer import known_folder
import windows_shell

VERSION = "1.0.0-ar09d4-experimental"


def package_command(action, expected):
    """Visual user entry; explicit headless opt-in for CI and automation."""
    core.require(action in ("setup","center","verify","uninstall","diagnose","center-probe") and core.sha(expected), "package command identity")
    extra = ' --payload "%~dp0payload" --manifest "%~dp0manifest.json"' if action=="setup" else ""
    visual = ('if /i "%~1"=="--headless" goto headless\r\n'
              '"%~dp0BCE Studio.exe" guided --intent '+action+' --version '+VERSION+' --digest '+expected+'\r\n'
              'exit /b %errorlevel%\r\n:headless\r\n') if action in ("setup","center","uninstall") else ""
    cmd = ('@echo off\r\nsetlocal DisableDelayedExpansion\r\n'+visual+
           '"%~dp0BCE Studio.exe" '+action+extra+
           ' --version '+VERSION+' --digest '+expected+'\r\n'
           'exit /b %errorlevel%\r\n')
    return cmd.encode("ascii")


@contextmanager
def missing_runtime_probe(python, root, workspace):
    """Temporarily withdraw only the runner-owned runtime on its own volume.

    Runner temp can be D: while LocalAppData is C:. Use a unique sibling
    directory outside both managed trees so the refusal is due to the missing
    manifest member, not an unexpected file inside the payload.
    """
    python = Path(python)
    root, workspace = core.safe_dir(root), core.safe_dir(workspace)
    core.require(python.is_relative_to(root) and not python.is_relative_to(workspace),
                 "negative probe outside installed runtime")
    old = core.file_hash(python)
    backup = Path(tempfile.mkdtemp(prefix="bce-negative-runtime-", dir=root.parent))
    saved = backup / "python.exe"
    moved = False
    try:
        core.safe_dir(backup)
        core.require(not backup.is_relative_to(root) and not backup.is_relative_to(workspace)
                     and not root.is_relative_to(backup) and not workspace.is_relative_to(backup),
                     "negative backup overlaps managed tree")
        core.require(core.no_link(python).st_dev == backup.stat().st_dev,
                     "negative backup must be on installed runtime volume")
        core.require(not os.path.lexists(saved), "negative backup occupied")
        python.rename(saved)
        moved = True
        core.require(not os.path.lexists(python) and core.file_hash(saved) == old,
                     "negative runtime withdrawal identity")
        yield
    finally:
        if moved:
            # Never overwrite an unexpected replacement. Retain the exact
            # backup rather than deleting it if restoration itself fails.
            core.require(not os.path.lexists(python), "negative runtime replacement appeared")
            saved.rename(python)
            core.require(core.file_hash(python) == old, "negative runtime restore identity")
        backup.rmdir()


def main():
    wanted = {"GITHUB_REPOSITORY": "AcoBenny/BCE-Studio",
              "GITHUB_REF": "refs/heads/development/bce-llm-converter",
              "GITHUB_EVENT_NAME": "push", "GITHUB_RUN_ATTEMPT": "1",
              "RUNNER_OS": "Windows", "RUNNER_ARCH": "X64"}
    core.require(os.name == "nt" and all(os.environ.get(k) == v for k,v in wanted.items()),
                 "native ephemeral qualification required")
    sha = git("rev-parse", "HEAD")
    core.require(sha == os.environ["GITHUB_SHA"] and git("rev-parse","HEAD^") == sys.argv[1],
                 "checkout lineage")
    stage = Path(sys.argv[2])
    evidence = stage/"evidence"
    phase=sys.argv[3] if len(sys.argv)==4 else ""
    core.require(phase in ("prepare","lifecycle"),"explicit runner phase required")
    if phase=="prepare":
        prepare(sha,stage,evidence)
    else:
        lifecycle(sha,stage,evidence)


def prepare(sha,stage,evidence):
    report = {"schema": "BCE-ARENA-PACKAGE-1", "source_commit": sha,
              "parent": sys.argv[1], "status": "HOLD", "steps": {},
              "distribution": "INDEPENDENT_REVIEW_HOLD", "physical": "NOT_RUN",
              "reused": {"installed_synthetic": "29/29 at 109ffc987b6aa5b4461729b2061cf9e410251c54",
                         "wrapper_prior": "6/6 run 51348650228; fresh wrapper required because old bytes unavailable",
                         "installed_native_prior": "34/34 run 51348650228; prior exact artifact unavailable"}}
    def save():
        (evidence/"package-qualification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    def step(name, f):
        start = time.monotonic()
        try:
            result = f()
            report["steps"][name] = {"status":"PASS","seconds":round(time.monotonic()-start,3)}
            return result
        except BaseException as e:
            report["steps"][name] = {"status":"FAIL","detail":str(e)[:400]}
            raise
        finally:
            save()
    def execute(args, expected=0, **kwargs):
        result = subprocess.run([str(x) for x in args], timeout=450, **kwargs)
        core.require(result.returncode == expected, "native exit "+str(result.returncode))
    save()
    package = stage/"package"
    package.mkdir()
    payload = package/"payload"
    payload.mkdir()
    lock = ROOT/"app/alpha/bootstrap-lock.json"
    ps = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    roles = step("arena_layout",lambda:assembly.attach_arena_application(payload,ROOT,converter=True,native=True,diagnostic=True))
    roles.update(assembly.attach_arena_installer(payload))
    def source_closure():
        actual=core.make_manifest(payload,VERSION,roles)
        pinned=(ROOT/"app/ar09-source-manifest.json").read_bytes()
        core.require(actual==pinned,"AR09 exact source manifest mismatch")
        report["source_manifest_sha256"]=core.digest(actual)
        (evidence/"source-manifest.json").write_bytes(actual)
    step("source_manifest",source_closure)
    step("runtime_acquisition", lambda: execute([ps,"-NoLogo","-NoProfile","-NonInteractive",
        "-ExecutionPolicy","Bypass","-File",ROOT/"app/alpha/bootstrap.ps1",
        "-AcquireRuntimeOnly","-ApproveDependencyDownload"]))
    runtime = ROOT/(".bce-alpha-runtime-"+core.file_hash(lock)[1][:16])
    rr, provenance = step("runtime_receipt",lambda:attach_runtime(payload,runtime,lock,
                                                   path_report=evidence/"runtime-paths.json"))
    roles.update(rr)
    raw = step("payload_manifest",lambda:core.make_manifest(payload,VERSION,roles))
    manifest = package/"manifest.json"
    core.write_new(manifest,raw)
    expected=core.digest(raw)
    (evidence/"package-manifest.json").write_bytes(raw)
    report.update(manifest_sha256=expected,manifest_files=len(roles),runtime_provenance=provenance)
    normalized=json.loads(raw)
    normalized["files"]=[x for x in normalized["files"] if x["path"]!="runtime-provenance.json"]
    fingerprint=core.digest(json.dumps(normalized,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8"))
    report["payload_equivalence"]={"files":len(normalized["files"]),"sha256":fingerprint,
        "previous_4450_sha256":"5ada646fe722bc3e34c616ba848aa925b94d55859235be08145094aae8ae3042",
        "matches_previous":fingerprint=="5ada646fe722bc3e34c616ba848aa925b94d55859235be08145094aae8ae3042",
        "runtime_receipt_matches_previous":provenance["runtime_receipt_sha256"]=="4bd5f3977fdd8d93d6729d2acbac36d90047ee2a8b834c9fbca1e2b634ee2419"}
    save()
    exe=package/"BCE Studio.exe"
    shutil.copyfile(stage/"dist"/"BCE-Arena-Installer.exe",exe)
    report["wrapper"]={"bytes":core.file_hash(exe)[0],"sha256":core.file_hash(exe)[1]}
    step("legacy_negative",lambda:execute([exe,"install-candidate"],expected=2))
    step("frozen_ui",lambda:execute([exe,"probe"]))
    # The package-side digest is a consistency pin only; trust must originate
    # outside the package. User must retain package for maintenance commands.
    core.write_new(package/"bce-launch.json", json.dumps({"version":VERSION,"digest":expected},sort_keys=True).encode("ascii"))
    for name,action in (("Install.cmd","setup"),("Launch.cmd","center"),
                        ("Verify.cmd","verify"),("Uninstall.cmd","uninstall"),
                        ("Diagnose.cmd","diagnose"),("CenterProbe.cmd","center-probe")):
        core.write_new(package/name,package_command(action,expected))
    note = """BCE Arena Windows x64 - experimental internal owner-test candidate.
Verify the archive SHA-256 independently before extracting; the digest in
the commands is not a signature or independent trust anchor.
Extract to a new ordinary folder; double-click BCE Studio.exe and confirm the published archive checksum was verified. Select Install or Open BCE Studio. Install.cmd and Launch.cmd open the same guided window; --headless retains the automation interface. CenterProbe.cmd checks mapped Center readiness; Diagnose.cmd runs the full
disposable installed Native / GGUF / C17 / Hybrid diagnostic and writes a ZIP;
Verify.cmd checks installed integrity. Close BCE before Uninstall.cmd.
Keep this extracted package for maintenance; uninstall preserves workspace.
No model weights, cloud inference, global Python install or automatic download.
Rust Native R2.1 primary; Python Reference explicitly selectable.
Stories260K C17/Hybrid was demonstrated internally on Linux, source-free after
conversion. No trained model is included; other models are not thereby qualified.
Gemma4 remains on HOLD. Physical Windows/GPU and independent review remain open.
This candidate has a separate version identity; do not overwrite an existing
package or shortcut. Use the existing verified maintenance path for any transition.
Owner-authorized public experimental storage; no new redistribution license or signing approval.
The actual runtime is python-build-standalone + NumPy, with original notice files retained.
The frozen installer incorporates a separate build-host CPython and PyInstaller
bootloader. Their actual notices and build metadata are collected below.
"""
    core.write_new(package/"README.txt",note.encode("utf-8"))
    for name in ("qualification.json", "build-packages.json", "python-version.txt", "source-manifest.json"):
        core.write_new(package/("build-"+name), (evidence/name).read_bytes())
    def collect_notices():
        dest=package/"notices";dest.mkdir()
        entries=[]
        venv=stage/"venv"
        base=Path(sys.base_prefix)
        roots={"runtime":payload/"runtime","build_site":venv/"Lib/site-packages",
               "build_python":base}
        for label, root in roots.items():
            for p in root.rglob("*"):
                if not p.is_file(): continue
                rel=p.relative_to(root)
                lower=p.name.lower()
                if label=="build_python" and any(x.lower() in ("site-packages","__pycache__") for x in rel.parts):
                    continue
                if ("license" not in lower and "licence" not in lower and
                    "notice" not in lower and "copyright" not in lower and
                    "copying" not in lower and lower not in ("metadata","license.terms")):
                    continue
                # Avoid traversing unrelated toolcache metadata; preserve exact notice bytes.
                if p.stat().st_size>4*1024*1024: continue
                raw=p.read_bytes()
                out=dest/(str(len(entries)).zfill(4)+"-"+p.name)
                core.write_new(out,raw)
                entries.append({"component":label,"source":rel.as_posix(),"file":out.name,
                                "bytes":len(raw),"sha256":core.digest(raw)})
        core.require(any(e["component"]=="runtime" and "license" in e["source"].lower() for e in entries),
                     "runtime license missing")
        core.require(any(e["component"]=="build_site" and "pyinstaller" in e["source"].lower()
                         and ("license" in e["source"].lower() or "copying" in e["source"].lower()) for e in entries),
                     "PyInstaller license missing")
        core.require(any(e["component"]=="build_python" and "license" in e["source"].lower() for e in entries),
                     "build Python license missing")
        inv={"status":"OBSERVED_NOT_INDEPENDENTLY_REVIEWED","entries":entries,
             "limitations":["MSVC and bundled native library redistribution review open",
                            "Python source/archive rights and toolchain closure review open",
                            "artifact-specific legal review not independently performed"]}
        data=core.canonical(inv)
        core.write_new(package/"notice-inventory.json",data)
        (evidence/"notice-inventory.json").write_bytes(data)
        report["notice_entries"]=len(entries)
        return inv
    step("notice_collection",collect_notices)
    # Exact top-level package inventory, including commands and wrapper, does
    # not attest rights. Payload inventory separately verified by installer.
    files={}
    for p in sorted(package.rglob("*")):
        if p.is_file():
            n,h=core.file_hash(p)
            files[p.relative_to(package).as_posix()]={"bytes":n,"sha256":h}
    receipt=core.canonical({"source_commit":sha,"version":VERSION,"files":files,
                           "status":"EXPERIMENTAL_HOLD_REFERENCE"})
    core.write_new(package/"package-receipt.json",receipt)
    (evidence/"package-receipt.json").write_bytes(receipt)
    report["package_receipt_sha256"]=core.digest(receipt)
    archive=stage/"BCE-Arena-Windows-x64-experimental.zip"
    extracted=stage/"extracted candidate"
    def archive_roundtrip():
        with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
            for p in sorted(package.rglob("*")):
                if p.is_file(): z.write(p,p.relative_to(package).as_posix())
        with zipfile.ZipFile(archive) as z:
            core.require(z.testzip() is None and set(z.namelist()) == set(files)|{"package-receipt.json"},
                         "ZIP inventory/CRC")
            z.extractall(extracted)
        for name, item in files.items():
            core.require(core.file_hash(extracted/name)==(item["bytes"],item["sha256"]),"ZIP roundtrip")
        core.require(core.file_hash(extracted/"package-receipt.json")[1]==core.digest(receipt),"receipt roundtrip")
        report["archive"]={"bytes":core.file_hash(archive)[0],"sha256":core.file_hash(archive)[1],
                           "public_upload":False}
    step("archive_roundtrip",archive_roundtrip)
    local=known_folder("F1B32785-6FBA-4FCF-9D55-7B8E7F157091")
    root=local/"BCE-Studio-Arena-Application"
    workspace=local/"BCE-Studio-Arena-Workspace"
    core.require(not os.path.lexists(root) and not os.path.lexists(workspace),"fresh runner roots required")
    workspace.mkdir()
    witness=workspace/"owner.txt"
    core.write_new(witness,b"unchanged owner data")
    def cmd(name):
        execute([Path(os.environ["SystemRoot"])/"System32/cmd.exe","/d","/c",name,"--headless"],cwd=extracted)
    step("one_click_install",lambda:cmd("Install.cmd"))
    step("installed_verify",lambda:cmd("Verify.cmd"))
    record=windows_shell.read_record(root)
    core.require(record is not None and " center " in record["contract"]["arguments"],"owned Center shortcut")
    step("installed_center_readiness",lambda:cmd("CenterProbe.cmd"))
    diag=evidence/"installed-diagnostic.zip"
    step("installed_native_diagnostic",lambda:execute([extracted/exe.name,"diagnose",
         "--version",VERSION,"--digest",expected,"--report",diag]))
    with zipfile.ZipFile(diag) as z:
        result=json.loads(z.read("report.json"))
    core.require(result["status"]=="PASS" and result["product_mode"]=="installed-native"
                 and len(result["checks"])==34 and all(c["status"]=="PASS" for c in result["checks"]),
                 "installed Native diagnostic gate")
    report["installed_diagnostic"]={"checks":34,"sha256":core.file_hash(diag)[1],
        "scope":"fresh exact candidate: previous archive not recoverable; previous diagnostic 34/34 retained as historical proof"}
    # Only the ephemeral runner-owned installed tree is modified by these
    # targeted negative controls. Always restore exact original bytes before
    # any subsequent operation; no user workspace or package archive mutation.
    directory,_=core.verify_installed(root,VERSION,expected)
    installed=directory/"payload"
    initial=core.active(root)
    def workspace_snapshot():
        return {p.relative_to(workspace).as_posix():core.file_hash(p) for p in workspace.rglob("*") if p.is_file()}
    before=workspace_snapshot()
    core.require("owner.txt" in before and witness.read_bytes()==b"unchanged owner data", "owner witness changed before controls")
    core.require(initial=={"version":VERSION,"manifest_sha256":expected},"active version before controls")
    def refused(argv):
        proc=subprocess.run([str(x) for x in argv],timeout=120,cwd=extracted,
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        core.require(proc.returncode!=0,"negative operation unexpectedly accepted")
        return proc.returncode
    def reject_modified_native():
        engine=installed/"app/native/engine.exe"
        old=core.file_hash(engine)
        with engine.open("r+b") as h:
            h.seek(-1,os.SEEK_END);b=h.read(1);h.seek(-1,os.SEEK_END);h.write(bytes([b[0]^1]))
        try:
            code=refused([extracted/exe.name,"center-probe","--version",VERSION,"--digest",expected])
        finally:
            with engine.open("r+b") as h:
                h.seek(-1,os.SEEK_END);h.write(b)
        core.require(core.file_hash(engine)==old and core.active(root)==initial,"native restore/active identity")
        core.verify_installed(root,VERSION,expected)
        report["modified_native_exit"]=code
    step("modified_native_refused",reject_modified_native)
    report.update(technical_status="TECHNICAL_PASS",status="TECHNICAL_PASS_LIFECYCLE_PENDING",
                  workspace_baseline={k:list(v) for k,v in before.items()})
    save()
    return


def lifecycle(sha,stage,evidence):
    report=json.loads((evidence/"package-qualification.json").read_text(encoding="utf-8-sig"))
    def save():
        (evidence/"package-qualification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    def step(name, f):
        start = time.monotonic()
        try:
            result = f()
            report["steps"][name] = {"status":"PASS","seconds":round(time.monotonic()-start,3)}
            return result
        except BaseException as e:
            report["steps"][name] = {"status":"FAIL","detail":str(e)[:400]}
            raise
        finally:
            save()
    def execute(args, expected=0, **kwargs):
        result = subprocess.run([str(x) for x in args], timeout=450, **kwargs)
        core.require(result.returncode == expected, "native exit "+str(result.returncode))
    core.require(report["status"]=="TECHNICAL_PASS_LIFECYCLE_PENDING" and
                 report["technical_status"]=="TECHNICAL_PASS" and
                 report["source_commit"]==sha and report["parent"]==sys.argv[1],
                 "lifecycle requires exact technical phase")
    custody=json.loads((evidence/"release-custody.json").read_text(encoding="utf-8-sig"))
    core.require(custody["status"]=="DRAFT_CUSTODY_VERIFIED" and custody["draft"] is True
                 and custody["prerelease"] is True and custody["source_commit"]==sha
                 and custody["archive_sha256"]==report["archive"]["sha256"]
                 and custody["bytes"]==report["archive"]["bytes"], "verified draft custody required")
    admission=json.loads((evidence/"experimental-admission.json").read_text(encoding="utf-8-sig"))
    core.require(admission["status"]=="OWNER_EXPERIMENTAL_ELIGIBLE" and
                 all(admission["checks"].values()), "experimental notices required")
    archive=stage/"BCE-Arena-Windows-x64-experimental.zip"
    core.require(core.file_hash(archive)==(report["archive"]["bytes"],report["archive"]["sha256"]),
                 "archive changed between phases")
    raw=(evidence/"package-manifest.json").read_bytes()
    expected=core.digest(raw)
    core.require(expected==report["manifest_sha256"],"manifest changed between phases")
    extracted=core.safe_dir(stage/"extracted candidate")
    exe=extracted/"BCE Studio.exe"
    core.require(core.file_hash(exe)==(report["wrapper"]["bytes"],report["wrapper"]["sha256"]),
                 "wrapper changed between phases")
    ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    local=known_folder("F1B32785-6FBA-4FCF-9D55-7B8E7F157091")
    root=core.safe_dir(local/"BCE-Studio-Arena-Application")
    workspace=core.safe_dir(local/"BCE-Studio-Arena-Workspace")
    witness=workspace/"owner.txt"
    record=windows_shell.read_record(root)
    core.require(record is not None and " center " in record["contract"]["arguments"], "owned Center shortcut")
    def cmd(name):
        execute([Path(os.environ["SystemRoot"])/"System32/cmd.exe","/d","/c",name,"--headless"],cwd=extracted)
    # Only the ephemeral runner-owned installed tree is modified by these
    # targeted negative controls. Always restore exact original bytes before
    # any subsequent operation; no user workspace or package archive mutation.
    directory,_=core.verify_installed(root,VERSION,expected)
    installed=directory/"payload"
    initial=core.active(root)
    def workspace_snapshot():
        return {p.relative_to(workspace).as_posix():core.file_hash(p) for p in workspace.rglob("*") if p.is_file()}
    before=workspace_snapshot()
    core.require({k:list(v) for k,v in before.items()}==report["workspace_baseline"],
                 "owner workspace changed between phases")
    core.require(initial=={"version":VERSION,"manifest_sha256":expected},"active version changed between phases")
    def refused(argv):
        proc=subprocess.run([str(x) for x in argv],timeout=120,cwd=extracted,
                            stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        core.require(proc.returncode!=0,"negative operation unexpectedly accepted")
        return proc.returncode
    def reject_missing_runtime():
        python=installed/"runtime/python.exe"
        old=core.file_hash(python)
        with missing_runtime_probe(python,root,workspace):
            code=refused([extracted/exe.name,"center-probe","--version",VERSION,"--digest",expected])
        core.require(core.file_hash(python)==old and core.active(root)==initial,"runtime restore/active identity")
        core.verify_installed(root,VERSION,expected)
        report["missing_runtime_exit"]=code
    step("missing_runtime_refused",reject_missing_runtime)
    def powershell_negative():
        from windows_installer import run_shortcut_process
        system32=Path(os.environ["SystemRoot"])/"System32"
        candidate=stage/"negative-shell.lnk"
        try:
            run_shortcut_process(candidate,installed/"runtime/python.exe",system32,ps,"","exit 37")
        except subprocess.CalledProcessError as e:
            core.require(e.returncode==37 and not candidate.exists(),"PowerShell negative exit/side effect")
        else:
            raise ValueError("PowerShell negative returned success")
        core.verify_installed(root,VERSION,expected)
        report["powershell_negative_exit"]=37
    step("powershell_negative",powershell_negative)
    def recover_shortcut():
        nonlocal record
        link=Path(record["contract"]["link"])
        args=[installed/"runtime/python.exe","-I","-B",installed/"installer/installer_cli.py",
              "unshortcut","--root",root,"--workspace",workspace,"--version",VERSION,"--digest",expected]
        execute(args)
        core.require(not link.exists() and windows_shell.read_record(root) is None and
                     core.active(root)==initial,"owned shortcut removal did not preserve activation")
        cmd("Install.cmd")  # same admitted version: existing payload reused; recover owned link
        record=windows_shell.read_record(root)
        core.require(record is not None and Path(record["contract"]["link"])==link and
                     windows_shell.native_identity(link)==record["identity"] and
                     core.active(root)==initial,"owned shortcut recovery failed")
        core.verify_installed(root,VERSION,expected)
    step("owned_shortcut_recovery",recover_shortcut)
    core.require(workspace_snapshot()==before,"negative/recovery changed owner workspace")
    step("one_click_uninstall",lambda:cmd("Uninstall.cmd"))
    core.require(core.active(root) is None and not (root/"versions"/VERSION).exists()
                 and not os.path.lexists(record["contract"]["link"]), "owned uninstall incomplete")
    core.require(before==workspace_snapshot() and witness.read_bytes()==b"unchanged owner data","workspace modified")
    report.update(workspace_preserved=True,status="INTERNAL_PACKAGE_PASS_DISTRIBUTION_HOLD")
    save()

if __name__=="__main__":
    main()


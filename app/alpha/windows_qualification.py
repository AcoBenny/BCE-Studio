"""One isolated hosted Windows qualification. No release or real model."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[2]
BASE = "38965ae065b1a3fafd1637f54f39e4c96d4726ce"
REF = "refs/heads/development/bce-llm-converter"

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate_context():
    expected = {"GITHUB_REPOSITORY": "AcoBenny/BCE-Studio", "GITHUB_REF": REF,
                "GITHUB_EVENT_NAME": "push", "GITHUB_RUN_ATTEMPT": "1",
                "RUNNER_OS": "Windows", "RUNNER_ARCH": "X64"}
    if os.name != "nt" or any(os.environ.get(k) != v for k, v in expected.items()):
        raise RuntimeError("qualification context refused")
    sha = git("rev-parse", "HEAD")
    if sha != os.environ.get("GITHUB_SHA") or git("rev-parse", "HEAD^") != BASE:
        raise RuntimeError("source lineage refused")
    return sha

def main():
    sha = validate_context()
    base = Path(os.environ["RUNNER_TEMP"]) / ("bce-wq-" + os.environ["GITHUB_RUN_ID"])
    base.mkdir()
    evidence = base / "evidence"
    evidence.mkdir()
    report = {"schema": "BCE-WQ-1", "source_commit": sha, "parent": BASE,
              "run_id": os.environ["GITHUB_RUN_ID"], "platform": sys.platform,
              "WQ01": "NOT_RUN", "WQ02": "NOT_RUN", "WQ03": "NOT_RUN",
              "WQ04": "HOLD_REVIEWED_BUILD_INPUTS", "WQ05": "NOT_RUN",
              "physical": "NOT_RUN", "steps": {}}

    def save():
        (evidence / "qualification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    def run(name, args, timeout, cwd=None):
        start = time.monotonic()
        try:
            rc = subprocess.run([str(x) for x in args], cwd=cwd, timeout=timeout,
                                check=False, stdin=subprocess.DEVNULL).returncode
            status = "PASS" if rc == 0 else "FAIL"
        except subprocess.TimeoutExpired:
            rc, status = None, "TIMEOUT"
        except OSError:
            rc, status = None, "ERROR"
        report["steps"][name] = {"status": status, "exit": rc, "seconds": round(time.monotonic()-start, 3)}
        save()
        print("WQ", name, status, flush=True)
        return status == "PASS"

    def extract(archive, dest):
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None:
                raise RuntimeError("preview integrity")
            manifest = json.loads(z.read("BCE-Alpha-Next/PREVIEW_MANIFEST.json"))
            if manifest["source_commit"] != sha:
                raise RuntimeError("preview revision")
            files = manifest["files"]
            if set(z.namelist()) != {"BCE-Alpha-Next/"+n for n in files} | {"BCE-Alpha-Next/PREVIEW_MANIFEST.json"}:
                raise RuntimeError("preview membership")
            dest.mkdir()
            for name in z.namelist():
                rel = Path(name).relative_to("BCE-Alpha-Next")
                if rel.is_absolute() or ".." in rel.parts or rel.drive:
                    raise RuntimeError("unsafe preview")
                raw = z.read(name)
                if str(rel).replace("\\", "/") != "PREVIEW_MANIFEST.json" and hashlib.sha256(raw).hexdigest() != files[rel.as_posix()]:
                    raise RuntimeError("preview digest")
                out = dest / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                with out.open("xb") as f:
                    f.write(raw)

    def reports(src, prefix):
        for p in sorted(src.glob("BCE_Diagnostic_*.zip")):
            if p.stat().st_size <= 2_000_000:
                with zipfile.ZipFile(p) as z:
                    if z.testzip() is not None:
                        continue
                shutil.copyfile(p, evidence / (prefix + p.name))

    save()
    try:
        archive = base / "preview.zip"
        if not run("compose_exact_preview", [sys.executable, "-B", ROOT/"app/alpha/pack_preview.py",
                                             "--commit", sha, "--output", archive], 120):
            return 2
        report["preview_sha256"] = digest(archive)
        parent = base / "BCE-Alpha"
        extract(archive, parent)
        child = parent / "BCE-Alpha-Next"
        extract(archive, child)
        lock = parent / "app/alpha/bootstrap-lock.json"
        spec = json.loads(lock.read_text())
        runtime = parent / (".bce-alpha-runtime-" + digest(lock)[:16])
        private = runtime / "python" / spec["python_key"] / "python.exe"
        ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        def boot(where, *flags):
            return [ps, "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                    "-File", where/"app/alpha/bootstrap.ps1", *flags]
        diagnostic = run("fresh_bootstrap_diagnostic", boot(parent, "-DiagnosticOnly", "-ApproveDependencyDownload"), 1000)
        reports(parent, "fresh-")
        # No diagnostic replay: verify parent custody and exact interpreter once.
        if private.is_file() and (runtime/"receipt.json").is_file():
            receipt_before = digest(runtime/"receipt.json")
            reused = run("offline_parent_reuse", boot(child, "-ReuseParentRuntime", "-VerifyRuntimeOnly"), 180)
            reports(child, "reuse-")
            report["WQ01"] = "PASS" if reused and digest(runtime/"receipt.json") == receipt_before and not list(child.glob(".bce-alpha-stage-*")) else "FAIL"
            report["WQ02"] = "PASS" if diagnostic else "FAIL"
            report["WQ05"] = "SOURCE_E2E_PASS" if diagnostic else "FAIL"
        else:
            report["WQ01"] = "FAIL"
        # Independent native C25 tests on isolated temporary paths. System
        # Python fallback is explicitly recorded, not private-runtime evidence.
        interpreter = private if report["WQ01"] == "PASS" else Path(sys.executable)
        report["c25_runtime"] = "private" if interpreter == private else "runner"
        c25 = ROOT/"research/mb2-neural/c25"
        native = run("native_shell", [interpreter, "-B", "-m", "unittest", "-v",
                    "test_windows_shell.NativeShellTest.test_com_readback_and_owned_removal"], 180, c25)
        lifecycle = run("lifecycle_recovery", [interpreter, "-B", "-m", "unittest", "-v",
                    "test_lifecycle.LifecycleTest.test_install_resume_launch_remove",
                    "test_recovery.Recovery.test_cleanup_refuses_running_wrong_or_unknown_then_completes",
                    "test_recovery.Recovery.test_interrupted_removal_resumes_and_preserves_data",
                    "test_recovery.Recovery.test_owned_root_initialization_resume",
                    "test_recovery.Recovery.test_partial_stage_resume_and_unknown_refusal",
                    "test_recovery.Recovery.test_resume_published_payload_pending_shortcut_and_pointer",
                    "test_recovery.Recovery.test_shortcut_removal_interruption",
                    "test_installer_ui.ProductFlowTest.test_recover_after_shortcut_interruption",
                    "test_installer_ui.ProductFlowTest.test_ui_install_verify_start_uninstall"], 240, c25)
        report["WQ03"] = "PASS" if native and lifecycle else "FAIL"
        return 0 if all(report[x] == "PASS" for x in ("WQ01", "WQ02", "WQ03")) else 2
    finally:
        save()

if __name__ == "__main__":
    sys.exit(main())

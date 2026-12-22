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
BASE = "b8bcaf0733204031b09aeff5d8d56482713e29e5"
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
              "WQ01": "PASS_REUSED_50990253041", "WQ02": "NOT_RUN", "WQ03": "PASS_REUSED_50990253041",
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
        lock = parent / "app/alpha/bootstrap-lock.json"
        spec = json.loads(lock.read_text())
        runtime = parent / (".bce-alpha-runtime-" + digest(lock)[:16])
        private = runtime / "python" / spec["python_key"] / "python.exe"
        ps = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        def boot(where, *flags):
            return [ps, "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                    "-File", where/"app/alpha/bootstrap.ps1", *flags]
        diagnostic = run("converter_e2e_delta", boot(parent, "-DiagnosticOnly", "-ApproveDependencyDownload", "-DeltaDiagnostic"), 1000)
        reports(parent, "delta-")
        if private.is_file() and (runtime/"receipt.json").is_file():
            reg = run("c17_failed_regression", [private, "-B", "-m", "unittest", "-v",
                      "test_start_center.StartCenter.test_real_c17_start_no_generation_and_graceful_stop",
                      "test_start_center.StartCenter.test_converter_parent_death_signals_without_stdin"],
                      120, parent/"app/tests")
            report["WQ02"] = "PASS" if diagnostic and reg else "FAIL"
            report["WQ05"] = "SOURCE_E2E_PASS" if diagnostic and reg else "FAIL"
            # WQ04 advances independently: exercise the exact real installer
            # UI entry point (also callable from the eventual frozen wrapper).
            ui = run("wq04_installer_ui_probe", [private, "-B",
                     ROOT/"research/mb2-neural/c25/windows_installer.py", "--arena-ui-probe"], 60)
            report["WQ04"] = "SOURCE_UI_PASS_BUILD_HOLD" if ui else "SOURCE_UI_FAIL_BUILD_HOLD"
        return 0 if report["WQ02"] == "PASS" and report["WQ04"] == "SOURCE_UI_PASS_BUILD_HOLD" else 2
    finally:
        save()

if __name__ == "__main__":
    sys.exit(main())

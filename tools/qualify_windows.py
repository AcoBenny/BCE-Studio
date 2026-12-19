"""Windows end-to-end qualification of the assembled setup executable.

Runs the real artifact: install, verify, launch (native and reference), query a
verified 48 W answer over loopback HTTP, tamper detection, uninstall/reinstall
with workspace preservation. Emits one JSON receipt on success.

Never fabricates results: any failing step aborts with a non-zero exit code.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

VERSION = "1.0.0"


def need(ok, message):
    if not ok:
        raise SystemExit("QUALIFY HOLD: " + message)


def sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def run(args, env, timeout=180, expect=0):
    result = subprocess.run([str(a) for a in args], capture_output=True, text=True,
                            timeout=timeout, env=env)
    print("$ " + " ".join(str(a) for a in args))
    print(result.stdout.rstrip())
    if result.stderr.strip():
        print(result.stderr.rstrip(), file=sys.stderr)
    if expect is not None:
        need(result.returncode == expect,
             "command exited %d, expected %d: %s" % (result.returncode, expect, args[0]))
    return result


def inventory(root):
    root = Path(root)
    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            files[path.relative_to(root).as_posix()] = sha256(path)
    return files


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--setup", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    need(os.name == "nt", "this qualifier runs only on Windows")
    need(args.setup.is_file(), "setup executable missing")

    receipt = {"artifact": args.setup.name, "artifact_sha256": sha256(args.setup),
               "artifact_bytes": args.setup.stat().st_size, "steps": []}

    with tempfile.TemporaryDirectory(prefix="bce-qualify-") as temp:
        root = Path(temp) / "profile"
        env = dict(os.environ)
        env["BCE_INSTALL_ROOT"] = str(root)
        env["BCE_SKIP_REGISTRY"] = "1"
        env.pop("PYTHONPATH", None)
        app = root / ("app-" + VERSION)
        workspace = root / "workspace"

        run([args.setup, "--info"], env, expect=0)
        run([args.setup, "--install", "--no-launch", "--silent"], env, expect=0)
        need(app.is_dir(), "application directory missing after install")
        manifest = inventory(app)
        need("runtime/python.exe" in manifest, "embedded interpreter missing")
        need("app/launch.py" in manifest, "launcher missing")
        need("manifest.bce" in manifest, "package manifest missing from the installation")
        need("app/manifest.bce" not in manifest, "manifest must live at package root")
        receipt["files"] = len(manifest)
        receipt["engine_present"] = "app/engine.exe" in manifest
        receipt["steps"].append("install")

        verified = run([args.setup, "--verify", "--silent"], env, expect=0)
        need("VERIFIED" in verified.stdout, "verify did not confirm the installation")
        receipt["steps"].append("verify")

        python = app / "runtime" / "python.exe"
        launcher = app / "app" / "launch.py"

        native = run([python, "-B", "-I", "-S", launcher, "--data", workspace,
                      "--engine", "native", "--no-browser", "--selftest"], env, timeout=300, expect=0)
        need("BCE SELFTEST" in native.stdout, "native selftest did not report a result")
        native_report = json.loads(native.stdout.split("BCE SELFTEST ", 1)[1].splitlines()[0])
        need(native_report["answer"] == "48", "native selftest answer mismatch")
        need(native_report["engine"] == "Rust native", "native engine was not used")
        need(len(native_report["pages"]) == 5, "not all pages served")
        receipt["native"] = native_report
        receipt["steps"].append("native_selftest")

        reference = run([python, "-B", "-I", "-S", launcher, "--data", root / "workspace-reference",
                         "--engine", "reference", "--no-browser", "--selftest"], env, timeout=300,
                        expect=0)
        reference_report = json.loads(reference.stdout.split("BCE SELFTEST ", 1)[1].splitlines()[0])
        need(reference_report["engine"] == "Python reference", "reference engine label wrong")
        need(reference_report["answer"] == "48", "reference answer mismatch")
        receipt["reference"] = reference_report
        receipt["steps"].append("reference_selftest")

        # Tamper detection: one changed byte must stop verify and uninstall.
        target = app / "app" / "BCE-017" / "studio.py"
        original = target.read_bytes()
        target.write_bytes(original + b"\n# tampered\n")
        run([args.setup, "--verify", "--silent"], env, expect=3)
        run([args.setup, "--uninstall", "--silent"], env, expect=3)
        need(app.is_dir(), "uninstall removed a modified installation")
        target.write_bytes(original)
        run([args.setup, "--verify", "--silent"], env, expect=0)
        receipt["steps"].append("tamper_detection")

        # Workspace preservation across uninstall and reinstall.
        before = inventory(workspace) if workspace.is_dir() else {}
        revision_before = (workspace / "CURRENT").read_text().strip() if (workspace / "CURRENT").is_file() else None
        need(revision_before is not None, "workspace revision missing before uninstall")
        run([args.setup, "--uninstall", "--silent"], env, expect=0)
        need(not app.exists(), "application directory still present after uninstall")
        after = inventory(workspace) if workspace.is_dir() else {}
        need(before == after, "uninstall changed the workspace")
        run([args.setup, "--install", "--no-launch", "--silent"], env, expect=0)
        need(inventory(app) == manifest, "reinstall produced different files")
        need((workspace / "CURRENT").read_text().strip() == revision_before,
             "reinstall changed the workspace revision")
        receipt["workspace_files"] = len(after)
        receipt["steps"].append("uninstall_reinstall")

        run([args.setup, "--uninstall", "--silent"], env, expect=0)
        receipt["steps"].append("final_uninstall")
        receipt["workspace_preserved"] = workspace.is_dir()

        # Second profile with the real per-user integration enabled: uninstall
        # entry under HKCU plus Start Menu and Desktop shortcuts.
        reg_root = Path(temp) / "profile-registry"
        renv = dict(os.environ)
        renv["BCE_INSTALL_ROOT"] = str(reg_root)
        renv.pop("BCE_SKIP_REGISTRY", None)
        key = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\BCEStudio"

        def reg_value():
            query = subprocess.run(["reg", "query", "HKCU\\" + key, "/v", "DisplayVersion"],
                                   capture_output=True, text=True)
            return query.returncode == 0 and VERSION in query.stdout

        run([args.setup, "--install", "--no-launch", "--silent"], renv, expect=0)
        need(reg_value(), "per-user uninstall entry was not written")
        appdata = Path(os.environ["APPDATA"])
        programs = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "BCE Studio"
        start_menu = sorted(p.name for p in programs.glob("BCE Studio.*")) if programs.is_dir() else []
        need(start_menu, "Start Menu shortcut missing")
        desktop = Path(os.environ["USERPROFILE"]) / "Desktop"
        desktop_links = sorted(p.name for p in desktop.glob("BCE Studio.*"))
        run([args.setup, "--uninstall", "--silent"], renv, expect=0)
        need(not reg_value(), "per-user uninstall entry survived uninstall")
        need(not (programs.exists() and any(programs.iterdir())), "Start Menu entry survived uninstall")
        need(not desktop_links or all(not (desktop / name).exists() for name in desktop_links),
             "Desktop shortcut survived uninstall")
        receipt["registry_entry"] = True
        receipt["start_menu"] = start_menu
        receipt["desktop_shortcuts"] = desktop_links
        receipt["steps"].append("shell_integration")

    receipt["status"] = "PASS_IN_SCOPE"
    receipt["timestamp"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    text = json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    if args.report:
        args.report.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Explicit C25B installer interface; no automatic engine fallback.
Readiness probe uses a disposable workspace, never the owner's data.
"""
import argparse
import http.client
import os
import webbrowser
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
# Windows embeddable Python's ._pth can omit the script directory.
# Only add this manifest-owned sibling directory, not cwd or a user path.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from lifecycle import Lifecycle
import install_core as core


def _service(payload, python_rel, launcher_rel, engine, data, *, persistent,
             report=None, stop=None):
    python = payload / core.relpath(python_rel)
    launcher = payload / core.relpath(launcher_rel)
    core.safe_dir(python.parent)
    core.safe_dir(launcher.parent)
    core.no_link(python)
    core.no_link(launcher)
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith("PYTHON")}
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
               HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    proc = subprocess.Popen([str(python), "-B", str(launcher), "--data", str(data),
                             "--engine", engine, "--no-browser", "--port", "0"],
                            cwd=payload, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, errors="replace")
    lines = queue.Queue(maxsize=128)
    def drain():
        for line in proc.stdout:
            try:
                lines.put_nowait(line)
            except queue.Full:
                pass
    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    try:
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and proc.poll() is None:
            try:
                line = lines.get(timeout=0.2)
            except queue.Empty:
                continue
            match = re.fullmatch(r"BCE READY http://127\.0\.0\.1:(\d{1,5})/\s*", line)
            if not match:
                continue
            port = int(match[1])
            if not 0 < port < 65536:
                return False
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
            try:
                conn.request("GET", "/")
                response = conn.getresponse()
                if response.status != 200 or proc.poll() is not None:
                    return False
            finally:
                conn.close()
            if not persistent:
                return True
            url = "http://127.0.0.1:%d/" % port
            if report is not None:
                report("ready", url)
            print("BCE READY " + url, flush=True)
            print("Keep this window open. Ctrl+C stops the local service.", flush=True)
            try:
                webbrowser.open(url)
            except Exception:
                print("Open the verified loopback URL manually.", flush=True)
            try:
                if stop is not None:
                    # GUI supervisor can stop the child without blocking Tk.
                    while proc.poll() is None:
                        if stop.wait(0.2):
                            return True
                    return proc.returncode == 0
                return proc.wait() == 0
            except KeyboardInterrupt:
                return True
        return False
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        # A descendant retaining stdout is not allowed to block this supervisor.
        reader.join(timeout=1)
        if not reader.is_alive():
            proc.stdout.close()


def readiness(payload, python_rel, launcher_rel, engine):
    with tempfile.TemporaryDirectory(prefix="bce-probe-") as data:
        return _service(payload, python_rel, launcher_rel, engine, data, persistent=False)


def shell_paths(app):
    # Reuse C25B known folders and native WScript readback, not registry paths.
    import windows_installer as win
    programs = win.known_folder("A77F5D77-2E2B-44C3-A6A2-ABA601054A51")
    system32 = core.safe_dir(Path(os.environ["SystemRoot"]) / "System32")
    return programs, lambda p, t, a: win.native_link(p, t, system32, a)


# Included next to the installed CLI by assembly.attach_arena_installer.
INSTALLER_MODULES = ("installer_cli.py", "installer_ui.py", "lifecycle.py",
                     "install_core.py", "windows_shell.py", "windows_installer.py",
                     "assembly.py", "package_inventory.py")


def entrypoints(manifest, a, *, shell=False):
    names = {item["path"] for item in manifest["files"]}
    python = core.relpath(a.python_rel)
    launcher = core.relpath(a.launcher_rel)
    required = {str(python), str(launcher)}
    cli = None
    if shell:
        cli = core.relpath(a.cli_rel)
        core.require(cli.name == "installer_cli.py" and python.suffix.lower() == ".exe",
                     "explicit installed CLI and Windows Python required")
        required.update(str(cli.parent / name) for name in INSTALLER_MODULES)
    core.require(required <= names, "launcher or installer dependency not manifest-owned")
    return python, launcher, cli


def center_scope(payload, manifest=None):
    marker = payload / "app" / "converter-scope.txt"
    if not os.path.lexists(marker):
        return False
    expected = b"BCE-ARENA-INSTALLED-CONVERTER-1:EXPERIMENTAL_HOLD_REFERENCE\n"
    core.require(core.file_hash(marker) == (len(expected), core.digest(expected)),
                 "installed converter scope")
    if manifest is not None:
        names = {item["path"] for item in manifest["files"]}
        core.require({"app/converter-scope.txt", "app/start_center.py", "app/arena_converter.py",
                      "app/win_supervision.py"} <= names, "center entrypoints not manifest-owned")
    return True


def _center(payload, python_rel, launcher_rel, workspace, *, probe=False, report=None, auto_start=False):
    core.require(center_scope(payload), "converter scope absent")
    core.require(launcher_rel == "app/launch.py" and python_rel == "runtime/python.exe",
                 "explicit installed Arena runtime and launcher required")
    python = payload / core.relpath(python_rel)
    center = payload / "app" / "start_center.py"
    core.no_link(python)
    core.no_link(center)
    env = {k:v for k,v in os.environ.items() if not k.upper().startswith("PYTHON")}
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    args = [str(python), "-I", "-B", str(center), "--workspace", str(workspace)]
    if probe:
        args.append("--probe")
    if auto_start and not probe:
        args.append("--auto-start")
    if report is None or probe:
        return subprocess.run(args, cwd=payload, env=env, shell=False).returncode == 0
    report("progress", "Opening verified Start Center")
    proc = subprocess.Popen(args, cwd=payload, env=env, shell=False,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, errors="replace")
    mapped = threading.Event()
    def drain():
        for line in iter(lambda: proc.stdout.readline(65536), ""):
            if line.strip() == "BCE START CENTER READY":
                mapped.set()
                report("mapped", "Start Center visible; Arena readiness is shown there")
    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    # Do not terminate an owner session on startup timeout: the child may be
    # crossing its readiness boundary. UI reports timeout and retains ownership.
    deadline = time.monotonic() + 120
    warned = False
    while proc.poll() is None:
        if not mapped.is_set() and not warned and time.monotonic() >= deadline:
            report("timeout", "Start Center not mapped after 120 seconds; waiting safely")
            warned = True
        time.sleep(0.1)
    reader.join(timeout=1)
    if not reader.is_alive():
        proc.stdout.close()
    return mapped.is_set() and proc.returncode == 0


def _diagnose(payload, python_rel, launcher_rel, workspace, report):
    """Run the manifest-owned private diagnostic, never owner models/data."""
    core.require(center_scope(payload) and python_rel == "runtime/python.exe"
                 and launcher_rel == "app/launch.py", "explicit Arena diagnostic scope")
    python=payload/core.relpath(python_rel)
    diagnostic=payload/"app/alpha/diagnostic.py"
    core.no_link(python);core.no_link(diagnostic)
    report=Path(report)
    core.require(report.is_absolute() and report.suffix.lower()==".zip" and not os.path.lexists(report),
                 "fresh absolute diagnostic ZIP required")
    core.safe_dir(report.parent)
    core.require(not report.is_relative_to(payload.parent.parent.parent) and
                 not report.is_relative_to(workspace), "diagnostic report outside managed roots")
    env={k:v for k,v in os.environ.items() if not k.upper().startswith("PYTHON")}
    env.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    return subprocess.run([str(python),"-I","-B",str(diagnostic),"--report",str(report)],
                          cwd=payload,env=env,shell=False,timeout=420).returncode==0

def shortcut(app, a):
    import windows_shell as shell
    programs, make_link = shell_paths(app)
    with core.locked(app.root) as root:
        core.require(core.active(root) == {"version": a.version,
                     "manifest_sha256": a.digest}, "active identity mismatch")
        directory, manifest = core.verify_installed(root, a.version, a.digest)
        payload = directory / "payload"
        python, _, cli = entrypoints(manifest, a, shell=True)
        link = shell.install(root, app.workspace, programs, a.version, a.digest,
                             payload / python, payload / cli, a.python_rel,
                             a.launcher_rel, a.engine, make_link=make_link,
                             action="center" if center_scope(payload, manifest) else "start")
        core.verify_installed(root, a.version, a.digest)
        return link


def remove_shell(app, a):
    import windows_shell as shell
    with core.locked(app.root) as root:
        record = shell.read_record(root)
        if record is None or (record["contract"]["version"], record["contract"]["digest"]) != (a.version, a.digest):
            return
        programs, _ = shell_paths(app)
        shell.remove(root, app.workspace, programs, a.version, a.digest)


def main(argv=None, *, report=None, stop=None, visual=False):
    """Single dispatcher for CLI, graphical installer and installed shortcut."""
    report = report or (lambda kind, message: None)
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("init", "install", "setup", "recover", "verify",
                                     "probe", "start", "center", "center-probe", "diagnose", "shortcut", "unshortcut", "uninstall"))
    p.add_argument("--root", required=True)
    p.add_argument("--workspace", required=True)
    p.add_argument("--version")
    p.add_argument("--digest")
    p.add_argument("--source", type=Path)
    p.add_argument("--manifest", type=Path)
    p.add_argument("--python-rel")
    p.add_argument("--launcher-rel")
    p.add_argument("--cli-rel")
    p.add_argument("--report", type=Path)
    p.add_argument("--engine", choices=("native", "reference"), default="native")
    a = p.parse_args(argv)
    app = Lifecycle(a.root, a.workspace)
    if a.action == "init":
        app.initialize()
        return 0
    core.require(core.sha(a.digest), "trusted digest required")
    setup = a.action in ("setup", "recover")
    installing = setup or a.action == "install"
    if a.action != "install" or a.version is not None:
        core.version(a.version)
    if installing or a.action in ("probe", "start", "center", "center-probe", "diagnose", "shortcut"):
        core.require(a.python_rel and a.launcher_rel, "explicit launcher paths required")
    if setup or a.action == "shortcut":
        core.require(a.cli_rel, "explicit installed CLI path required")
    if installing:
        core.require(a.source and a.manifest, "source and manifest required")
        source = core.safe_dir(a.source)
        core.require(not source.is_relative_to(app.workspace) and
                     not app.workspace.is_relative_to(source), "source/workspace overlap")
        core.require(not source.is_relative_to(app.root) and
                     not app.root.is_relative_to(source), "source/application overlap")
        core.require(core.no_link(a.manifest).st_size <= core.MAX_MANIFEST, "manifest size")
        raw = a.manifest.read_bytes()
        manifest = core.parse_manifest(raw, a.digest)
        if a.version is not None:
            core.require(manifest["version"] == a.version, "requested version mismatch")
        a.version = manifest["version"]
        entrypoints(manifest, a, shell=setup)
        if setup:
            import windows_shell as shell
            programs, _ = shell_paths(app)
            link, pending = shell.locations(app.root, app.workspace, programs)
            if not os.path.lexists(app.root):
                # Refuse foreign shell entries before creating the first root.
                core.require(not os.path.lexists(link) and not os.path.lexists(pending),
                             "unowned shortcut or pending candidate exists")
                app.initialize()
    check = lambda payload: readiness(payload, a.python_rel, a.launcher_rel, a.engine)
    root = core.checked_root(app.root)
    with core.lease(root / ".arena-cli-lease"):
        if installing:
            if setup:
                import windows_shell as shell
                with core.locked(root):
                    record = shell.read_record(root)
                    if record is None:
                        core.require(not os.path.lexists(link) and not os.path.lexists(pending),
                                     "unowned shortcut or pending candidate exists")
                    else:
                        c = record["contract"]
                        core.require((c["version"], c["digest"]) == (a.version, a.digest),
                                     "remove previous owned shortcut before changing version")
                        core.require(c["link"] == str(link), "shortcut location changed")
            report("progress", "Verifying package and isolated service startup")
            app.install(source, raw, a.digest, check, report=report,
                        cancelled=stop.is_set if stop is not None else lambda: False)
            report("progress", "Version activated and verified")
            if setup:
                try:
                    link = shortcut(app, a)
                except Exception as exc:
                    # Retain verified installation, never remove an unknown link.
                    # Retrying the identical setup resumes publication safely.
                    raise RuntimeError("Payload active; shortcut incomplete. "
                                       "Resolve the conflict and use Recover: " + str(exc)) from exc
                report("progress", "Owned shortcut published: " + str(link))
        elif a.action == "verify":
            app.verify(a.version, a.digest)
        elif a.action == "probe":
            app.launch(a.version, a.digest, check)
        elif a.action == "start":
            app.launch(a.version, a.digest, lambda payload: _service(
                payload, a.python_rel, a.launcher_rel, a.engine, app.workspace,
                persistent=True, report=report, stop=stop))
        elif a.action in ("center", "center-probe"):
            # Hold the same lifecycle and CLI leases for the entire Center
            # session, including all supervised converter child processes.
            report("progress", "Verifying installed payload")
            app.launch(a.version, a.digest, lambda payload: _center(
                payload, a.python_rel, a.launcher_rel, app.workspace, probe=a.action == "center-probe",
                report=report if visual else None, auto_start=visual))
        elif a.action == "diagnose":
            core.require(a.report is not None, "fresh diagnostic report required")
            app.launch(a.version,a.digest,lambda payload:_diagnose(
                payload,a.python_rel,a.launcher_rel,app.workspace,a.report))
        elif a.action == "shortcut":
            link = shortcut(app, a)
            report("progress", "Owned shortcut published: " + str(link))
            print(link)
        elif a.action == "unshortcut":
            remove_shell(app, a)
        elif a.action == "uninstall":
            remove_shell(app, a)
            app.uninstall(a.version, a.digest)
    return 0


if __name__ == "__main__":
    # Existing owned Start Menu shortcut passes center; keep the exact
    # shortcut contract and add the visible launch boundary here.
    if len(sys.argv) > 1 and sys.argv[1] == "center" and os.name == "nt":
        import installer_ui
        request = tuple(sys.argv[1:])
        raise SystemExit(installer_ui.run_guided(
            lambda action, report, stop: main([action, *request[1:]], report=report, stop=stop, visual=True),
            actions=("center",), initial="center"))
    raise SystemExit(main())

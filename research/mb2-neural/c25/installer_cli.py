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
import tempfile
import threading
import time
from pathlib import Path
from lifecycle import Lifecycle
import install_core as core


def _service(payload, python_rel, launcher_rel, engine, data, *, persistent):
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
            print("BCE READY " + url, flush=True)
            print("Keep this window open. Ctrl+C stops the local service.", flush=True)
            try:
                webbrowser.open(url)
            except Exception:
                print("Open the verified loopback URL manually.", flush=True)
            try:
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


def shortcut(app, a):
    import windows_shell as shell
    programs, make_link = shell_paths(app)
    with core.locked(app.root) as root:
        core.require(core.active(root) == {"version": a.version,
                     "manifest_sha256": a.digest}, "active identity mismatch")
        directory, manifest = core.verify_installed(root, a.version, a.digest)
        payload = directory / "payload"
        candidates = [a.python_rel, a.launcher_rel, a.cli_rel]
        names = {item["path"] for item in manifest["files"]}
        core.require(all(str(core.relpath(p)) in names for p in candidates),
                     "shortcut executable and scripts must be manifest-owned")
        python, _, cli = [payload / core.relpath(p) for p in candidates]
        core.require(python.suffix.lower() == ".exe" and cli.name == "installer_cli.py",
                     "explicit installed CLI required")
        return shell.install(root, app.workspace, programs, a.version, a.digest,
                             python, cli, a.python_rel, a.launcher_rel, a.engine,
                             make_link=make_link)


def remove_shell(app, a):
    import windows_shell as shell
    with core.locked(app.root) as root:
        record = shell.read_record(root)
        if record is None or (record["contract"]["version"], record["contract"]["digest"]) != (a.version, a.digest):
            return
        programs, _ = shell_paths(app)
        shell.remove(root, app.workspace, programs, a.version, a.digest)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("init", "install", "verify", "probe", "start", "shortcut", "unshortcut", "uninstall"))
    p.add_argument("--root", required=True)
    p.add_argument("--workspace", required=True)
    p.add_argument("--version")
    p.add_argument("--digest")
    p.add_argument("--source", type=Path)
    p.add_argument("--manifest", type=Path)
    p.add_argument("--python-rel")
    p.add_argument("--launcher-rel")
    p.add_argument("--cli-rel")
    p.add_argument("--engine", choices=("native", "reference"), default="native")
    a = p.parse_args(argv)
    app = Lifecycle(a.root, a.workspace)
    if a.action == "init":
        app.initialize()
        return 0
    core.require(core.sha(a.digest), "trusted digest required")
    if a.action in ("install", "probe", "start", "shortcut"):
        core.require(a.python_rel and a.launcher_rel, "explicit launcher paths required")
    if a.action == "shortcut":
        core.require(a.cli_rel, "explicit installed CLI path required")
    check = lambda payload: readiness(payload, a.python_rel, a.launcher_rel, a.engine)
    # Serialize whole lifecycle operations, including receipt + shell publication.
    # Start holds this lease and Lifecycle's core lock until the service exits.
    root = core.checked_root(app.root)
    with core.lease(root / ".arena-cli-lease"):
        if a.action == "install":
            core.require(a.source and a.manifest, "source and manifest required")
            core.require(core.no_link(a.manifest).st_size <= core.MAX_MANIFEST, "manifest size")
            app.install(a.source, a.manifest.read_bytes(), a.digest, check)
        else:
            core.version(a.version)
            if a.action == "verify":
                app.verify(a.version, a.digest)
            elif a.action == "probe":
                app.launch(a.version, a.digest, check)
            elif a.action == "start":
                app.launch(a.version, a.digest, lambda payload: _service(
                    payload, a.python_rel, a.launcher_rel, a.engine,
                    app.workspace, persistent=True))
            elif a.action == "shortcut":
                print(shortcut(app, a))
            elif a.action == "unshortcut":
                remove_shell(app, a)
            else:
                # A changed or unknown recorded shortcut blocks automatic removal.
                # If interrupted after shell removal, normal C25B recovery resumes.
                remove_shell(app, a)
                app.uninstall(a.version, a.digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


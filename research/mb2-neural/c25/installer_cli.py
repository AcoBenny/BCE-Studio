"""Explicit C25B installer interface; no automatic engine fallback.
Readiness probe uses a disposable workspace, never the owner's data.
"""
import argparse
import http.client
import queue
import re
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from lifecycle import Lifecycle
import install_core as core


def readiness(payload, python_rel, launcher_rel, engine):
    python = payload / core.relpath(python_rel)
    launcher = payload / core.relpath(launcher_rel)
    core.no_link(python)
    core.no_link(launcher)
    with tempfile.TemporaryDirectory(prefix="bce-probe-") as data:
        proc = subprocess.Popen([str(python), str(launcher), "--data", data,
                                 "--engine", engine, "--no-browser", "--port", "0"],
                                cwd=payload, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        lines = queue.Queue(maxsize=128)
        def drain():
            for line in proc.stdout:
                try:
                    lines.put_nowait(line)
                except queue.Full:
                    pass
        threading.Thread(target=drain, daemon=True).start()
        try:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and proc.poll() is None:
                try:
                    line = lines.get(timeout=0.2)
                except queue.Empty:
                    continue
                match = re.fullmatch(r"BCE READY http://127\.0\.0\.1:(\d{1,5})/\s*", line)
                if match:
                    port = int(match[1])
                    if not 0 < port < 65536:
                        return False
                    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                    try:
                        conn.request("GET", "/")
                        response = conn.getresponse()
                        return response.status == 200 and proc.poll() is None
                    finally:
                        conn.close()
            return False
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            proc.stdout.close()


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("init", "install", "verify", "probe", "uninstall"))
    p.add_argument("--root", required=True)
    p.add_argument("--workspace", required=True)
    p.add_argument("--version")
    p.add_argument("--digest")
    p.add_argument("--source", type=Path)
    p.add_argument("--manifest", type=Path)
    p.add_argument("--python-rel")
    p.add_argument("--launcher-rel")
    p.add_argument("--engine", choices=("native", "reference"), default="native")
    a = p.parse_args(argv)
    app = Lifecycle(a.root, a.workspace)
    if a.action == "init":
        app.initialize()
        return 0
    core.require(core.sha(a.digest), "trusted digest required")
    if a.action in ("install", "probe"):
        core.require(a.python_rel and a.launcher_rel, "explicit launcher paths required")
    check = lambda payload: readiness(payload, a.python_rel, a.launcher_rel, a.engine)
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
        else:
            app.uninstall(a.version, a.digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

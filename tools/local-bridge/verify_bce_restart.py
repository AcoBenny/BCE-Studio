"""Verify the installed BCE synthetic demo across two native process lifecycles."""

import argparse
import http.client
import json
import os
import queue
import re
import sqlite3
import subprocess
import threading
import time
from contextlib import closing, contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from local_delivery import sha256

SOURCE = "Exemplu sintetic BCE Studio"
GOAL = ["power", "c1", "?v"]
RESULT = ["power", "c1", "48"]
PARENTS = [["current", "c1", "4"], ["voltage", "c1", "12"]]
MANIFEST_SHA256 = "42f5de8d23e48aa907cd88ea3108050d7ad47450395ecfeb63ce88a0e804ab20"

# Closing the pipe requests the installed launcher's own KeyboardInterrupt
# cleanup. Browser auto-open is suppressed for this headless lifecycle probe.
WORKER = """
import _thread, runpy, sys, threading, webbrowser

def wait_for_shutdown():
    sys.stdin.buffer.read()
    _thread.interrupt_main()

webbrowser.open = lambda *args, **kwargs: False
threading.Thread(target=wait_for_shutdown, daemon=True).start()
sys.argv = [sys.argv[1], 'launch']
runpy.run_path(sys.argv[0], run_name='__main__')
"""


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def snapshot(workspace):
    revision = (workspace / "CURRENT").read_text("ascii").strip()
    require(re.fullmatch(r"[a-f0-9]{64}", revision), "Invalid saved revision")
    saved = workspace / ("rev-" + revision)
    database = saved / "store.db"
    manifest = json.loads((saved / "manifest.json").read_bytes())
    fingerprint = sha256(database)
    require(fingerprint == manifest["db_sha256"], "Saved database hash mismatch")
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "SQLite integrity check failed")
    return revision, fingerprint


@contextmanager
def launch(executable, package, env):
    process = subprocess.Popen([executable, "-I", "-B", "-S", "-c", WORKER, package / "package.py"],
                               cwd=package, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
    lines = queue.Queue()

    def capture_output():
        with process.stdout:
            for line in process.stdout:
                lines.put(line.strip())
        lines.put(None)

    threading.Thread(target=capture_output, daemon=True).start()
    observed = False
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                line = lines.get(timeout=max(0.1, deadline - time.monotonic()))
            except queue.Empty:
                break
            if line is None:
                raise RuntimeError(f"BCE exited before startup, code {process.wait(timeout=2)}")
            if line.startswith("BCE HOLD:"):
                raise RuntimeError(line)
            if line.startswith("BCE READY | "):
                url = urlsplit(line.removeprefix("BCE READY | "))
                require(url.scheme == "http" and url.hostname == "127.0.0.1" and url.port
                        and url.path == "/plasticity", "Unexpected BCE startup URL")
                yield process.pid, url.port
                observed = True
                return
        raise RuntimeError("BCE did not become ready")
    finally:
        process.stdin.close()
        try:
            code = process.wait(timeout=15)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("BCE did not respond to graceful shutdown") from exc
        if observed:
            require(code == 0, "BCE did not shut down cleanly")


def request(port, path, *, token=None, data=None):
    headers = {"X-BCE-Session": token} if token else {}
    if data is not None:
        headers.update({"Content-Type": "application/json", "Origin": f"http://127.0.0.1:{port}"})
    with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=5)) as connection:
        connection.request("POST" if data is not None else "GET", path,
                           json.dumps(data) if data is not None else None, headers)
        response = connection.getresponse()
        require(response.status == 200, f"Unexpected HTTP {response.status} for {path}")
        return response.read(1024 * 1024)


def observe(port, revision):
    require(b"plasticity" in request(port, "/plasticity").lower(), "BCE UI did not load")
    match = re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"', request(port, "/"))
    require(match, "BCE loopback session token unavailable")
    token = match[1].decode("ascii")
    state = json.loads(request(port, "/state", token=token))
    require(state["engine"] == "Rust native" and state["revision"] == revision,
            "BCE opened a different revision or engine")
    result = json.loads(request(port, "/query", token=token, data=GOAL))
    require(result["status"] == "OK" and result["verified"] is True and result["matches"] == [RESULT]
            and result["revision"] == revision, "The saved demo did not yield verified 48 W")
    nodes = [node for node in result["proof"] if node["atom"] == RESULT]
    require(len(nodes) == 1 and sorted(nodes[0]["parents"]) == PARENTS and nodes[0]["source"] == SOURCE,
            "The expected demo proof and provenance were not observed")
    # Keep the complete result proof in memory for comparison only.
    return result["proof"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-app-data", type=Path, default=Path(os.environ["LOCALAPPDATA"]))
    args = parser.parse_args()
    require(os.name == "nt", "This probe requires Windows Native")
    local_app_data = args.local_app_data.resolve()
    app = local_app_data / "BCEStudio"
    package = app / "app-0.7-candidate"
    workspace = app / "workspace"
    executable = package / "runtime/python.exe"
    env = dict(os.environ, LOCALAPPDATA=str(local_app_data))
    require(sha256(package / "manifest.json") == MANIFEST_SHA256, "Installed manifest differs from the qualified ZIP")
    subprocess.run([executable, "-I", "-B", "-S", package / "package.py", "verify"],
                   cwd=package, env=env, stdout=subprocess.PIPE, check=True, timeout=30)
    expected = snapshot(workspace)
    for step in ("before_restart", "after_restart"):
        require(not (workspace / "writer.lock").exists(), "Close BCE gracefully before the probe")
        with launch(executable, package, env) as (pid, port):
            proof = observe(port, expected[0])
            if step == "before_restart":
                original_pid, original_proof = pid, proof
            else:
                require(pid != original_pid and proof == original_proof, "Process or proof did not reproduce")
        require(not (workspace / "writer.lock").exists() and snapshot(workspace) == expected,
                "Shutdown did not release its lock or preserve the saved database")
    print(json.dumps({
        "status": "PASS", "engine": "Rust native", "http_ui": 200,
        "distinct_processes": True, "graceful_exits": 2, "writer_lock_released": True,
        "saved_revision_and_db_unchanged": True, "reimported": False,
        "value_w": 48, "proof_verified_and_reproduced": True, "proof_nodes": len(proof),
        "demo_proof": {"atom": RESULT, "parents": PARENTS, "source": SOURCE},
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

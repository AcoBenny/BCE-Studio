"""BCE Studio 1.0.0 launcher: loopback-only local workspace, explicit engine.

Owned explicit data only; no model service, no cloud calls, no external assets.
The launcher never changes frozen research sources: it only selects the engine,
chooses a loopback port and starts the existing reference server unchanged.
"""
import argparse
import json
import os
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
VERSION = "1.0.0"
READY_PREFIX = "BCE READY "


def log(logfile, message):
    line = "%s %s" % (time.strftime("%Y-%m-%dT%H:%M:%S"), message)
    print(line, flush=True)
    if logfile is not None:
        try:
            with logfile.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        except OSError:
            pass


def engine_candidates(app_dir, requested):
    """Return [(label, path-or-None)] in preference order; never silent about a loss."""
    native = app_dir / ("engine.exe" if os.name == "nt" else "engine")
    if requested == "reference":
        return [("Python reference", None)]
    if requested == "native":
        return [("Rust native", native)]
    if native.is_file():
        return [("Rust native", native), ("Python reference", None)]
    return [("Python reference", None)]


def start_store(store_cls, data_dir, label, exe_path, logfile):
    log(logfile, "engine attempt: %s (%s)" % (label, exe_path if exe_path else "no executable"))
    store = store_cls(data_dir, exe_path)
    state = store.state()
    return store, state


def open_server(store, server_cls, port):
    return server_cls(store, port)


def wait_until_listening(server_obj, timeout=10.0):
    import socket
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", server_obj.server_port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.05)
    return False


def selftest(port, token_getter):
    """Real loopback HTTP checks against the running server; no browser automation."""
    import http.client
    import re

    results = []

    def call(path, token=None, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        headers = {}
        if token:
            headers["X-BCE-Session"] = token
        if body is not None:
            headers["Content-Type"] = "application/json"
            headers["Origin"] = "http://127.0.0.1:%d" % port
        try:
            conn.request("GET" if body is None else "POST", path,
                         None if body is None else json.dumps(body), headers)
            response = conn.getresponse()
            raw = response.read()
            return response.status, raw, dict(response.getheaders())
        finally:
            conn.close()

    for page in ("/", "/evolution", "/cognition", "/imagination", "/plasticity"):
        status, raw, headers = call(page)
        if status != 200:
            raise SystemExit("selftest: page %s returned %s" % (page, status))
        if b"default-src 'none'" not in headers.get("Content-Security-Policy", "").encode():
            raise SystemExit("selftest: CSP missing on %s" % page)
        token = re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"', raw)
        if token is None:
            raise SystemExit("selftest: session token missing on %s" % page)
        results.append(page)

    token = token_getter()
    data = {"source": "owned launcher selftest",
            "facts": [["voltage", "c", "12"], ["resistance", "c", "3"]],
            "rules": ["ohm-current", "electrical-power"]}
    preview = json.loads(call("/preview", token, data)[1])
    committed = json.loads(call("/commit", token, {"data": data, "digest": preview["digest"],
                                                  "rights": True})[1])
    answer = json.loads(call("/query", token, ["power", "c", "?v"])[1])
    if not answer.get("verified") or answer.get("matches") != [["power", "c", "48"]]:
        raise SystemExit("selftest: query mismatch %r" % (answer,))
    state = json.loads(call("/state", token)[1])
    return {"pages": results, "revision": committed["revision"], "answer": "48",
            "cells": state["total"], "engine": state["engine"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description="BCE Studio local workspace")
    parser.add_argument("--data", type=Path, default=None, help="workspace directory")
    parser.add_argument("--engine", choices=("auto", "native", "reference"), default="auto")
    parser.add_argument("--exe", type=Path, default=None, help="native engine executable")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--log", type=Path, default=None)
    args = parser.parse_args(argv)

    logfile = args.log
    sys.path.insert(0, str(APP_DIR / "BCE-022-R2"))
    from plasticity_r2 import Store, server  # noqa: E402  (path set above)

    if args.data is None:
        if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
            data_dir = Path(os.environ["LOCALAPPDATA"]) / "BCEStudio" / "workspace"
        else:
            data_dir = APP_DIR.parent / "workspace-dev"
    else:
        data_dir = args.data
    log(logfile, "BCE Studio %s starting; workspace %s" % (VERSION, data_dir))

    if args.exe is not None:
        candidates = [("Rust native", args.exe)]
    else:
        candidates = engine_candidates(APP_DIR, args.engine)

    store = None
    failures = []
    for label, exe_path in candidates:
        try:
            store, state = start_store(Store, data_dir, label, exe_path, logfile)
            break
        except Exception as exc:  # reported, never silently downgraded
            failures.append("%s: %s" % (label, exc))
            log(logfile, "engine failed: %s: %s" % (label, exc))
    if store is None:
        log(logfile, "no engine available: %s" % "; ".join(failures))
        print("BCE HOLD: no usable engine (%s)" % "; ".join(failures), file=sys.stderr)
        return 2

    handler = open_server(store, server, args.port)
    port = handler.server_port
    url = "http://127.0.0.1:%d/" % port
    thread = threading.Thread(target=handler.serve_forever, daemon=True)
    thread.start()
    if not wait_until_listening(handler):
        store.close()
        print("BCE HOLD: server did not start", file=sys.stderr)
        return 2

    log(logfile, "engine selected: %s" % state["engine"])
    log(logfile, "revision %s, %s/%s cells" %
        (state["revision"][:12], state["active"], state.get("capacity_max", state.get("capacity"))))
    print(READY_PREFIX + url, flush=True)

    if args.selftest:
        try:
            token = None
            import http.client
            import re
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
            conn.request("GET", "/")
            raw = conn.getresponse().read()
            conn.close()
            token = re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"', raw).group(1).decode()
            report = selftest(port, lambda: token)
            report["engine"] = state["engine"]
            print("BCE SELFTEST " + json.dumps(report, sort_keys=True), flush=True)
        finally:
            handler.shutdown()
            thread.join(5)
            store.close()
        return 0

    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            log(logfile, "browser open failed; use the URL above")
    print("Keep this window open. Press Ctrl+C to stop the local server.", flush=True)

    try:
        while thread.is_alive():
            thread.join(0.5)
    except KeyboardInterrupt:
        log(logfile, "shutdown requested")
    finally:
        handler.shutdown()
        thread.join(10)
        handler.server_close()
        store.close()
        log(logfile, "stopped")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        sys.exit(1)

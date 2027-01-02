"""Non-inference App Server transport qualification using the pinned OBS observer.

Only initialize/initialized are permitted. No credentials, account lookup, model
listing, thread/start, turn/start, resume, or calls to an existing daemon.
A real local handshake is not a model-session, isolation or P03 receipt.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import tempfile
import threading
import time

OBS_SHA256 = "41bbf6e33e33a82530613c85cf940079431d12a0cbc4daeb1e36559d2f67bd9b"
MAX_LINE = 1024 * 1024
MAX_LINES = 32


class TransportHold(Exception):
    pass


def need(ok, code):
    if not ok:
        raise TransportHold(code)


def load_observer(path):
    path = Path(path).resolve()
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == OBS_SHA256, "OBS_SOURCE_DRIFT")
    spec = importlib.util.spec_from_file_location("pinned_rca_obs", path)
    module = importlib.util.module_from_spec(spec)
    # Execute only the already verified bytes, avoiding an unchecked pyc cache.
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def handshake(codex_path, observer_path, timeout=8):
    obs = load_observer(observer_path)
    need(type(timeout) is int and 1 <= timeout <= 20, "INVALID_TIMEOUT")
    binary = Path(codex_path).resolve()
    need(binary.is_file(), "CLI_NOT_AVAILABLE")
    start = time.monotonic()
    evidence = {
        "decision": "HOLD_TRANSPORT", "protocol": "app-server stdio",
        "model_sessions": 0, "model_calls_dispatched": 0,
        "requests_sent": [], "observer_class": "NOT_RUN",
        "network_namespace_isolation": "NOT_VERIFIED",
        "exact_model_build": "UNKNOWN", "memory_isolation": "NOT_VERIFIED",
        "p03_execution_authorized": False,
    }
    with tempfile.TemporaryDirectory(prefix="rca-harness-") as tmp:
        root = Path(tmp)
        home = root / "home"
        codex_home = root / "codex"
        work = root / "work"
        for p in (home, codex_home, work):
            p.mkdir(mode=0o700)
        # Explicit environment allowlist. No inherited auth/API keys, proxy
        # credentials, project config, session cookies or current CODEX_HOME.
        env = {
            "PATH": os.defpath, "HOME": str(home), "CODEX_HOME": str(codex_home),
            "XDG_CONFIG_HOME": str(home / ".config"),
            "XDG_CACHE_HOME": str(home / ".cache"),
            "TMPDIR": str(root), "LANG": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        proc = None
        raw = []
        q = queue.Queue(maxsize=MAX_LINES + 1)
        reader = None
        try:
            proc = subprocess.Popen(
                [str(binary), "app-server", "--listen", "stdio://",
                 "-c", "analytics.enabled=false"],
                cwd=work, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            def read():
                try:
                    for _ in range(MAX_LINES + 1):
                        line = proc.stdout.readline(MAX_LINE + 1)
                        q.put_nowait(line)
                        if not line or len(line) > MAX_LINE:
                            return
                except (OSError, ValueError, queue.Full):
                    return
            reader = threading.Thread(target=read, daemon=True)
            reader.start()
            req = {"id": 1, "method": "initialize",
                   "params": {"clientInfo": {"name": "rca-harness-probe",
                   "version": "0.9.0"}, "capabilities": {"experimentalApi": False}}}
            proc.stdin.write((json.dumps(req) + "\n").encode())
            proc.stdin.flush()
            evidence["requests_sent"].append("initialize")
            deadline = time.monotonic() + timeout
            reply = None
            for _ in range(MAX_LINES):
                remaining = deadline - time.monotonic()
                need(remaining > 0, "INITIALIZE_TIMEOUT")
                try:
                    line = q.get(timeout=remaining)
                except queue.Empty:
                    raise TransportHold("INITIALIZE_TIMEOUT") from None
                need(line and len(line) <= MAX_LINE, "INVALID_OR_ENDED_STREAM")
                raw.append(line)
                msg = obs.loads(line)
                need(msg.get("error") is None, "INITIALIZE_RPC_ERROR")
                need(not ("method" in msg and "id" in msg), "UNHANDLED_SERVER_REQUEST")
                if msg.get("id") == 1:
                    need(type(msg["id"]) is int and "result" in msg, "INVALID_RPC_REPLY")
                    reply = msg["result"]
                    break
            need(isinstance(reply, dict), "MISSING_INITIALIZE_REPLY")
            need(all(isinstance(reply.get(k), str) and reply[k] for k in
                     ("codexHome", "platformFamily", "platformOs", "userAgent")),
                 "INITIALIZE_SCHEMA_DRIFT")
            need(Path(reply["codexHome"]).resolve() == codex_home, "PROFILE_NOT_ISOLATED")
            evidence["fresh_profile_readback"] = True
            evidence["initialize_response_valid"] = True
            # This is the protocol's notification, not a model RPC.
            proc.stdin.write(b'{"method":"initialized"}\n')
            proc.stdin.flush()
            evidence["requests_sent"].append("initialized")
            projection = obs.observe(raw)
            evidence["observer_class"] = projection["decision"]
            evidence["observer_relevant_notification_count"] = projection["relevant_notification_count"]
            need(projection["thread"] is None and projection["turn_sha256"] is None,
                 "UNEXPECTED_MODEL_SESSION_EVENT")
            evidence["decision"] = "HANDSHAKE_PASS_NO_MODEL_SESSION"
        except (TransportHold, obs.InvalidTrace, OSError, ValueError) as exc:
            evidence["failure"] = str(exc) if isinstance(exc, TransportHold) else "TRANSPORT_INVALID"
        finally:
            # Close stdin, then bound cleanup. Never retry a failed exchange.
            if proc is not None:
                if proc.stdin:
                    try:
                        proc.stdin.close()
                    except OSError:
                        pass
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=3)
                    evidence["forced_cleanup"] = True
                else:
                    evidence["forced_cleanup"] = False
                evidence["process_exit_code"] = proc.returncode
                evidence["process_reaped"] = proc.poll() is not None
                if reader:
                    reader.join(timeout=1)
                if proc.stdout:
                    proc.stdout.close()
        if evidence["decision"] == "HANDSHAKE_PASS_NO_MODEL_SESSION" and (
                evidence.get("process_exit_code") != 0 or evidence.get("forced_cleanup")):
            evidence["decision"] = "HOLD_TRANSPORT_LIFECYCLE"
    evidence["temporary_profile_removed"] = not root.exists()
    evidence["wall_ms"] = round((time.monotonic() - start) * 1000)
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observer", type=Path, default=Path(__file__).resolve().parent.parent /
                        "RCA-beta-0.9-OBS" / "observer.py")
    parser.add_argument("--codex", default=shutil.which("codex"))
    args = parser.parse_args()
    try:
        need(args.codex is not None, "CLI_NOT_AVAILABLE")
        result = handshake(args.codex, args.observer)
    except (TransportHold, OSError, ValueError):
        result = {"decision": "HOLD_TRANSPORT_PREFLIGHT", "model_sessions": 0,
                  "p03_execution_authorized": False}
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["decision"] == "HANDSHAKE_PASS_NO_MODEL_SESSION" else 2


if __name__ == "__main__":
    raise SystemExit(main())

"""G16.6R isolated, owner-opt-in Windows direct GGUF harness endpoint.

Original ANN owns all tokenization, model admission, dispatch and release.
No tools, warmth, GPU, converter, external binding or implicit fallback.
"""
import argparse
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import select
import socket
import sys
import threading
import time
import uuid
from dataclasses import dataclass

ROOT = Path(__file__).resolve().parents[3]
PINS = {
    "docs/ann/product_controller.py": "812e3ca655244154abede93c871df9250f7e573e881c99d788ba4fd0c5c4432f",
    "docs/ann/product_chat.py": "0d8f6b50844ffe4a3b311d621af6779bbaa8839d926c0f5d614c76e3e06494bf",
    "docs/ann/product_observations.py": "9a252fb6e601361698a01c2632e1f1d0da55cf69dcffc407e43c2d790853da1f",
    "docs/ann/product_settings.py": "93da13da9645cefc532e5a18d4155b24f98e2bfdadebecd9502f000f8f5815bc",
    "docs/ann/product_runtime.py": "44d859bd1b18cfe281f3d7b56ae1a87330e553d9c4741fb3c9a48734ae5cb78e",
    "docs/ann/navigator.py": "f901dbb2de8bbaf30fe28b08babb4d4ec91847ebacefd9b8e3dc64b0c6342ce7",
    "docs/ann/model_map.py": "1c07921b1a835c0e2db8db545a8eab1dc7a3895e8549893956487b69260c06da",
    "docs/ann/backend_bridge.py": "a0e25aea85af6edddb7c776a8fb45e1782e7ebe7f9b7d85af3b7e8708c4511cf",
    "docs/ann/alpha_pilot.py": "9cd803b719acd23144938ed2b0cd73a940d1317fb5b25c5a3bf0a258e8e8d97e",
    "docs/ann/ggml_native_probe.py": "51dd5e9767523bc45a4c01af5e37a659c69913ffe0ce19f41f0072aafedfb030",
    "docs/ann/gpu_offload.py": "e7d90c947e59274fc5423265179bb04bddddcc99df78cf2e61aad770f71ea34e",
    "docs/ann/real_model_probe.py": "9fdf5c8356b5188765c6ef13a1694539cb55d4d367059dfe745e15accff17ee4",
    "docs/ann/pilot_qualification.py": "92106051ba36f9f32f3e8585a88248faa9ff9cb206fdf486566fa847fe36f7c7",
    "research/bce-executable-memory/BCE-RACA/cog004_resources.py": "882ef164fc920dfbca0d9a135af81a0f4b716aa6f124da0166f3316af5e22f68",
    "docs/ann/local_preflight.py": "9c43d0f49acc9ac382b2ff4e64512977dca3dde2e22ef0798cf342c480696d17",
    "research/bce-executable-memory/BCE-RACA/cognitive_frames.py": "9fe7f8ce70637d7389ae64fe613c8e7d8096770a3bbbbabb4d051543d24ae2ef",
    "research/bce-executable-memory/BCE-FCR015/gguf_inspector.py": "62a18536e271fa9c085e4dd6d5a78d2c044fa563ebe22767fc68eed33c4cd67f",
    "research/bce-executable-memory/BCE-FCR015/conversion_contracts.py": "e501f0effd842f5ab8d8dc797d12cad6c9167fd949560c30ef7eae5cdd4f9010",
    "docs/ann/product_diagnostic.py": "17373adbe236f380b9175a272a6d8e99906381841a01933fd8a6c3e2f6c3aa3d",
    "docs/ann/hardware_governor.py": "5d3848d5dfedbb87d06dd40b3b7ffab41adc44bdf58fba5586751a80d4ae65c5",
    "docs/ann/hardware_discovery.py": "0f3fb08e65ceaad9d01d8da45f05ef6541f2018923a889bd838272251fd1b501",
    "docs/ann/policy_memory.py": "2a726ced37f1dbdfb070c1090e838910670ba299fc8f4643f16032a1ed900e85",
    "docs/ann/product_discovery.py": "5dd39e8e534c242bf0c522c8b8046c8e31d90b8295ed6a5de501581058fdb3d3"
}

ROLES = ("Rapid", "Mediu", "Complex")
PROFILES = (0, 256, 512, 1024, 2048, 4096)
SCHEMA = "BCE-GENESIS-G16.6R-1"
MAX_BODY = 32768
MAX_TEXT = 65536
MAX_IDS = 4096
MAX_CONNECTIONS = 8
DEADLINE = 1000
POLL = .05
HEX = re.compile(r"[a-f0-9]{32}")
TOKEN = re.compile(r"[A-Za-z0-9_-]{32,128}")
CODE = re.compile(r"HOLD_[A-Z0-9_]{1,96}")


def need(ok, code):
    if not ok:
        raise ValueError(code)


def verify_sources():
    for path, digest in PINS.items():
        p = ROOT/path
        with p.open("rb") as f:
            need(hashlib.file_digest(f, "sha256").hexdigest() == digest, "HOLD_SOURCE_REVISION")
        module = sys.modules.get(p.stem)
        if module is not None:
            need(Path(module.__file__).resolve() == p.resolve(), "HOLD_SOURCE_PATH")


verify_sources()
sys.path.insert(0, str(ROOT/"docs/ann"))
try:
    import product_chat as chat
    from product_controller import Controller
    from product_settings import Settings, safe_chain
finally:
    sys.path.pop(0)
verify_sources()


def unique(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "HOLD_DUPLICATE_JSON_FIELD")
        result[key] = value
    return result


def nonfinite(_):
    raise ValueError("HOLD_JSON_NUMBER")


def reason(value, default="HOLD_BACKEND_CONTRACT"):
    return value if type(value) is str and CODE.fullmatch(value) else default


def normalize(data):
    """Only fields whose exact meaning is already implemented by the cold route."""
    need(type(data) is dict, "HOLD_REQUEST")
    if set(data) & {"tools", "tool_choice", "functions", "function_call", "parallel_tool_calls"}:
        raise ValueError("HOLD_TOOL_CALLING_UNSUPPORTED")
    need(not set(data)-{"model", "messages", "max_tokens", "max_completion_tokens", "stream",
         "stream_options", "context_tokens", "threads", "temperature", "seed", "n"}, "HOLD_REQUEST_FIELD")
    role = data.get("model")
    need(type(role) is str and role in ROLES, "HOLD_ROLE")
    stream = data.get("stream", False)
    need(type(stream) is bool, "HOLD_STREAM_REQUEST")
    options = data.get("stream_options", {})
    need(type(options) is dict and not set(options)-{"include_usage"}
         and type(options.get("include_usage", False)) is bool
         and ("stream_options" not in data or stream), "HOLD_STREAM_OPTIONS")
    need(not {"max_tokens", "max_completion_tokens"} <= set(data), "HOLD_AMBIGUOUS_TOKEN_LIMIT")
    context = data.get("context_tokens", 0)
    output = data.get("max_completion_tokens", data.get("max_tokens", 64))
    threads = data.get("threads", 2)
    need(type(context) is int and context in PROFILES and type(threads) is int and 1 <= threads <= 8
         and type(output) is int and 1 <= output <= min(2048, (context or 4096)//2)
         and (context or 4096)-output-16 > 0, "HOLD_REQUEST_BOUND")
    # Original pinned native dispatch sends temperature=0, seed=1, one completion.
    for field, expected in (("temperature", 0), ("seed", 1), ("n", 1)):
        v = data.get(field, expected)
        need(type(v) in ((int, float) if field == "temperature" else (int,))
             and v == expected, "HOLD_SAMPLER_UNSUPPORTED")
    messages = chat.messages(data.get("messages"))
    return dict(messages=messages, role=role, mode="manual", device="CPU", persistent=False,
                authorize=True, max_tokens=output, stream=stream, context_tokens=context, threads=threads), options.get("include_usage",False)


def usage(receipt, lease):
    need(receipt.get("id") == lease.task and receipt.get("role") == lease.role
         and receipt.get("status") == "PILOT_COMPLETION_RELEASE_PASS"
         and receipt.get("release") == "OWNED_JOB_EXIT"
         and type(receipt.get("real_dispatches")) is int and receipt["real_dispatches"] == 1
         and receipt.get("neural_inference") == "COMPLETION_OBSERVED", "HOLD_COMPLETION_CUSTODY")
    out = receipt.get("completion")
    need(type(out) is dict, "HOLD_COMPLETION_CONTRACT")
    text, p, n, stop = (out.get(k) for k in ("response", "tokens_evaluated", "tokens_predicted", "finish_reason"))
    actual = receipt.get("context_tokens")
    need(type(actual) is int and actual in PROFILES[1:] and actual <= (lease.context or 4096)
         and (lease.context == 0 or actual == lease.context), "HOLD_CONTEXT_BINDING")
    need(type(text) is str and text.strip() and len(text.encode("utf-8")) <= MAX_TEXT
         and type(p) is int and 0 < p <= actual and type(n) is int and 0 < n <= lease.output
         and p+n <= actual and stop in ("stop", "length"), "HOLD_COMPLETION_CONTRACT")
    return text, stop, dict(prompt_tokens=p, completion_tokens=n, total_tokens=p+n)


@dataclass
class Lease:
    request: str
    task: str
    role: str
    context: int
    output: int
    cancelled: bool = False
    sealed: bool = False


class Server(ThreadingHTTPServer):
    success_status = "PILOT_COMPLETION_RELEASE_PASS"
    allow_reuse_address = False
    daemon_threads = False
    block_on_close = True
    request_queue_size = MAX_CONNECTIONS

    def __init__(self, controller, token, port=0):
        need(type(token) is str and TOKEN.fullmatch(token), "HOLD_AUTH_TOKEN")
        self.controller = controller
        self.token = token
        self.gate = threading.RLock()
        self.slots = threading.BoundedSemaphore(MAX_CONNECTIONS)
        self.active = None
        self.used = set()
        self.blocked = False
        super().__init__(("127.0.0.1", port), Handler)
        self.host = "127.0.0.1:" + str(self.server_port)
        self.origin = "http://" + self.host

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()

    def handle_error(self, request, address):
        # No request paths, prompts, tokens, tracebacks or diagnostics in logs.
        pass

    def configured(self):
        state = self.controller.status()
        return [r for r in ROLES if state["roles"][r]["status"] == "CONFIGURED_NOT_ADMITTED"]

    def capabilities(self):
        return dict(schema=SCHEMA, scope="EXPERIMENTAL_COLD_CPU_TEXT_PROTOCOL",
                    roles=self.configured(), role_status="CONFIGURED_NOT_ADMITTED", auto_role=False,
                    device="CPU", runtime="LLAMA_CPP_B13667", model_formats=["GGUF"],
                    admission="ORIGINAL_PER_REQUEST", native_model_admitted=False,
                    stream=True, usage=True, cancellation="REQUEST_ID_OR_DISCONNECT",
                    tools="UNSUPPORTED", tool_execution=False, persistent=False, prefix_kv=False,
                    context_profiles=list(PROFILES), max_messages=chat.MAX_MESSAGES,
                    max_text_bytes=chat.MAX_TEXT_BYTES, max_output=2048, temperature=0, seed=1,
                    actual_harness_client="NOT_QUALIFIED")

    def start(self, body, request_id):
        with self.gate:
            need(not self.blocked, "HOLD_GATEWAY_UNKNOWN")
            need(self.active is None, "HOLD_CONTROLLER_OCCUPIED")
            need(request_id not in self.used and len(self.used) < MAX_IDS, "HOLD_REQUEST_ID_REUSE_OR_CAPACITY")
            # Refuse unavailable exact role without auto-substitution.
            need(body["role"] in self.configured(), "HOLD_SELECTED_ROLE_UNAVAILABLE")
            self.used.add(request_id)
            try:
                result = self.controller.generate(body)
                need(type(result) is dict, "HOLD_BACKEND_CONTRACT")
                if "id" not in result:
                    # Only an explicit original pre-dispatch HOLD may be returned.
                    need(type(result.get("real_dispatches")) is int and result["real_dispatches"] == 0
                         and reason(result.get("status"), "") != "", "HOLD_DISPATCH_UNKNOWN")
                    return None, reason(result["status"])
                task = result["id"]
                need(type(task) is str and HEX.fullmatch(task), "HOLD_TASK_IDENTITY")
                lease = Lease(request_id, task, body["role"], body["context_tokens"], body["max_tokens"])
                self.active = lease
                need(result.get("role") == lease.role and result.get("status") == "EXECUTION_PENDING",
                     "HOLD_TASK_BINDING")
                return lease, None
            except Exception:
                self.blocked = True
                if self.active is not None:
                    self.abort(self.active)
                    self.active = None
                raise ValueError("HOLD_DISPATCH_UNKNOWN")

    def abort(self, lease):
        with self.gate:
            if self.active is not lease or lease.sealed or lease.cancelled:
                return False
            lease.cancelled = True
            try:
                response = self.controller.stop_task(lease.task)
                status = response.get("status")
                if status in ("STOP_REQUESTED", "IDLE", "UNLOADED"):
                    return status == "STOP_REQUESTED"
                self.blocked = True
            except Exception:
                self.blocked = True
            return False

    def cancel(self, request_id):
        with self.gate:
            lease = self.active
            if lease is None or lease.request != request_id or lease.sealed or lease.cancelled:
                return False
            # Only the matching request, never controller.stop() or a global process kill.
            return self.abort(lease)

    def done(self, lease):
        with self.gate:
            if self.active is lease:
                self.active = None

    def seal(self, lease, receipt):
        with self.gate:
            need(self.active is lease and not lease.cancelled, "HOLD_CANCELLED")
            need(not self.controller.busy(), "HOLD_RELEASE_UNCONFIRMED")
            try:
                out = usage(receipt, lease)
            except Exception:
                self.blocked = True
                raise
            lease.sealed = True
            return out


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def log_message(self, *_):
        pass

    def send_error(self, code, message=None, explain=None):
        self.error(code, "HOLD_HTTP_PROTOCOL")

    def header(self, name):
        values = self.headers.get_all(name, [])
        need(len(values) <= 1, "HOLD_DUPLICATE_HEADER")
        return values[0] if values else None

    def permitted(self):
        try:
            need(self.header("Host") == self.server.host and self.header("Origin") in (None, self.server.origin),
                 "HOLD_ORIGIN")
            value = self.header("Authorization")
            if value is None or not hmac.compare_digest(value.encode(), ("Bearer "+self.server.token).encode()):
                self.error(401, "HOLD_AUTH")
                return False
        except (ValueError, UnicodeError) as exc:
            self.error(403, reason(str(exc), "HOLD_ORIGIN"))
            return False
        return True

    def headers_for(self, status, mime, size=None, request_id=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        if size is not None:
            self.send_header("Content-Length", str(size))
        if request_id is not None:
            self.send_header("X-BCE-Request-ID", request_id)
        self.end_headers()
        self.close_connection = True

    def reply(self, status, value, request_id=None):
        raw = json.dumps(value, ensure_ascii=True, allow_nan=False).encode()
        self.headers_for(status, "application/json; charset=utf-8", len(raw), request_id)
        self.wfile.write(raw)
        self.wfile.flush()

    def error(self, status, code, request_id=None):
        self.reply(status, {"error": {"message":code, "code":code, "type":"bce_hold"}}, request_id)

    def body(self):
        need(self.header("Transfer-Encoding") is None
             and (self.header("Content-Type") or "").lower() in ("application/json", "application/json; charset=utf-8"), "HOLD_BODY")
        size = self.header("Content-Length")
        need(size is not None and re.fullmatch(r"[0-9]{1,5}", size) and 0 < int(size) <= MAX_BODY, "HOLD_BODY_SIZE")
        raw = self.rfile.read(int(size))
        need(len(raw) == int(size), "HOLD_BODY_LENGTH")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=nonfinite)
        need(type(data) is dict, "HOLD_BODY")
        return data

    def do_GET(self):
        if not self.permitted():
            return
        try:
            need(self.header("Transfer-Encoding") is None and self.header("Content-Length") in (None, "0"), "HOLD_BODY")
            if self.path == "/v1/models":
                self.reply(200, {"object":"list", "data":[dict(id=r, object="model", created=0, owned_by="local",
                    admission="CONFIGURED_NOT_ADMITTED") for r in self.server.configured()]})
            elif self.path == "/v1/bce/capabilities":
                self.reply(200, self.server.capabilities())
            else:
                self.error(404, "HOLD_ROUTE")
        except (ValueError, KeyError, TypeError):
            self.error(400, "HOLD_REQUEST")

    def do_POST(self):
        if not self.permitted():
            return
        if self.path not in ("/v1/chat/completions", "/v1/bce/cancel"):
            self.error(404, "HOLD_ROUTE")
            return
        try:
            data = self.body()
            if self.path == "/v1/bce/cancel":
                need(set(data) == {"request_id"} and type(data["request_id"]) is str
                     and HEX.fullmatch(data["request_id"]), "HOLD_CANCEL_REQUEST")
                if self.server.cancel(data["request_id"]):
                    self.reply(202, {"status":"STOP_REQUESTED", "release":"PENDING"})
                else:
                    self.error(409, "HOLD_CANCEL_UNCONFIRMED" if self.server.blocked else "HOLD_REQUEST_NOT_ACTIVE")
                return
            body, include_usage = normalize(data)
            request_id = self.header("X-BCE-Request-ID")
            if request_id is None:
                request_id = uuid.uuid4().hex
            need(HEX.fullmatch(request_id), "HOLD_REQUEST_ID")
        except (ValueError, TypeError, UnicodeError, OSError, RecursionError) as exc:
            self.error(400, reason(str(exc), "HOLD_BODY"))
            return
        try:
            lease, hold = self.server.start(body, request_id)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            self.error(409, reason(str(exc)), request_id)
            return
        if hold:
            self.error(409, hold, request_id)
            return
        self.turn(lease, body["stream"], include_usage)

    def disconnected(self):
        """Detect full disconnect on non-stream requests as well as failed SSE writes."""
        readable, _, _ = select.select([self.connection], [], [], 0)
        if not readable:
            return False
        # HTTP/1.0 close-only: any extra request bytes or a FIN is not a valid next turn.
        return True

    def turn(self, lease, stream, include_usage):
        server = self.server
        started = False
        observed = ""
        created = int(time.time())
        def event(value):
            if type(value) is dict:
                value = json.dumps(value, ensure_ascii=True, allow_nan=False)
            self.wfile.write(("data: "+value+"\n\n").encode())
            self.wfile.flush()
        def chunk(delta, stop=None):
            value = dict(id="chatcmpl-"+lease.task, object="chat.completion.chunk", created=created,
                         model=lease.role, choices=[dict(index=0, delta=delta, finish_reason=stop)])
            if include_usage:
                value["usage"] = None
            return value
        def fail(code):
            if started:
                event({"error":{"message":code,"type":"bce_hold","code":code}})
            else:
                self.error(409, code, lease.request)
        try:
            if stream:
                self.headers_for(200, "text/event-stream; charset=utf-8", request_id=lease.request)
                started = True
                event(chunk({"role":"assistant"}))
            end = time.monotonic()+DEADLINE
            heartbeat = time.monotonic()
            while time.monotonic() < end:
                if self.disconnected():
                    server.abort(lease)
                    return
                t = server.controller.snapshot(lease.task)
                status = t.get("status")
                if t.get("id") != lease.task or t.get("role") != lease.role:
                    server.blocked = True
                    raise ValueError("HOLD_TASK_BINDING")
                if lease.cancelled:
                    fail("HOLD_CANCELLED")
                    return
                if stream and status in ("EXECUTION_PENDING", server.success_status):
                    current = t.get("stream_text")
                    need(type(current) is str and current.startswith(observed)
                         and len(current.encode("utf-8")) <= MAX_TEXT, "HOLD_STREAM_REVISION")
                    if current != observed:
                        event(chunk({"content":current[len(observed):]}))
                        observed = current
                if status != "EXECUTION_PENDING" and not server.controller.busy():
                    if status != server.success_status:
                        fail(reason(status))
                        return
                    # Check stream equality before sealing the terminal response.
                    if stream:
                        need(t.get("completion", {}).get("response") == observed, "HOLD_STREAM_COMPLETION")
                    text, stop, counts = server.seal(lease, t)
                    if stream:
                        event(chunk({}, stop))
                        if include_usage:
                            event(dict(id="chatcmpl-"+lease.task, object="chat.completion.chunk", created=created,
                                model=lease.role, choices=[], usage=counts))
                        event("[DONE]")
                    else:
                        self.reply(200, dict(id="chatcmpl-"+lease.task, object="chat.completion",
                            created=created, model=lease.role, choices=[dict(index=0,
                            message=dict(role="assistant",content=text),finish_reason=stop)], usage=counts), lease.request)
                    return
                if stream and time.monotonic()-heartbeat >= .25:
                    self.wfile.write(b": waiting\n\n")
                    self.wfile.flush()
                    heartbeat = time.monotonic()
                time.sleep(POLL)
            server.abort(lease)
            fail("HOLD_WAIT_TIMEOUT")
        except (OSError, ConnectionError):
            server.abort(lease)
        except Exception as exc:
            server.abort(lease)
            # Failure never produces a success terminal marker.
            try:
                fail(reason(str(exc)))
            except OSError:
                pass
        finally:
            server.done(lease)


def main(argv=None):
    """Explicit owner launch; secrets never written or passed to the native child."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--settings", type=Path, required=True, help="Existing ANN settings file")
    p.add_argument("--workspace", type=Path, required=True, help="New owner-controlled directory")
    p.add_argument("--port", type=int, default=8765)
    opts = p.parse_args(argv)
    token = os.environ.pop("BCE_HARNESS_TOKEN", None)
    if os.name != "nt":
        print("HOLD_WINDOWS_NATIVE_REQUIRED", file=sys.stderr)
        return 2
    controller = None
    server = None
    try:
        verify_sources()
        need(type(token) is str and TOKEN.fullmatch(token), "HOLD_AUTH_TOKEN")
        safe_chain(opts.settings)
        safe_chain(opts.workspace)
        need(opts.settings.is_file() and opts.workspace.parent.is_dir(), "HOLD_OWNER_PATH")
        opts.workspace.mkdir(mode=0o700, exist_ok=False)
        safe_chain(opts.workspace)
        controller = Controller(Settings(opts.settings), workspace=opts.workspace)
        server = Server(controller, token, opts.port)
        print("BCE HARNESS READY "+server.origin, flush=True)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print(reason(str(exc), "HOLD_STARTUP"), file=sys.stderr)
        return 2
    finally:
        if controller is not None:
            controller.close()
        if server is not None:
            server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

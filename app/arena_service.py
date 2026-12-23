"""Arena HTTP boundary: existing R2 handlers and store, explicit product scope."""
import json
import native_runtime

PAGES = ("/", "/evolution", "/cognition", "/imagination", "/plasticity")
GET = frozenset(PAGES + ("/studio.js", "/studio.css", "/evolution.js",
    "/cognition.js", "/imagination.js", "/plasticity.js", "/state", "/history",
    "/export", "/imagination-state", "/plasticity-state", "/plasticity-export",
    "/arena-info"))
POST = frozenset(("/preview", "/commit", "/query", "/revoke", "/navigate",
    "/inspect-cell", "/restore-preview", "/restore", "/page", "/clues",
    "/execute", "/imagine", "/consolidate-preview", "/consolidate", "/reuse",
    "/cascade-preview", "/cascade", "/bundle-preview", "/bundle-import"))


# One Arena product dispatch contract. Selectable is not readiness, model
# qualification or a distribution decision. Native stays held until AR02
# admits an exact binary and parity; finding an executable is not admission.
ROUTES = (
    ("Symbolic — reference", "symbolic", "reference", "Python reference"),
    ("C17 — Brain", "c17", None, "C17 CPU"),
    ("Hybrid — Brain", "hybrid", None, "C19 / H1–H4"),
    ("GGUF — prepare Brain", "gguf", None, "GGUF → Brain"),
)
NATIVE_HOLD = "Native Rust unavailable: AR02 qualification, exact custody and product admission required"


NATIVE_ROUTE = ("Symbolic — native", "symbolic", "native", "Rust native")

FCR_ROUTE = ("FCR015 — structured (source)", "fcr015", None, "FCR015 structured (source)")

def fcr_available():
    try:
        import arena_fcr
        return arena_fcr.available()
    except ImportError:
        return False

def selectable_modes():
    routes = (NATIVE_ROUTE,) + ROUTES if native_runtime.available() else ROUTES
    if fcr_available():
        routes += (FCR_ROUTE,)
    return {label: (mode, engine) for label, mode, engine, _ in routes}


def require_route(mode, engine=None):
    if (mode, engine) == ("symbolic", "native"):
        native_runtime.require_exe()
        return NATIVE_ROUTE[3]
    if (mode, engine) == ("fcr015", None):
        if not fcr_available():
            raise ValueError("FCR015 source route unavailable")
        return FCR_ROUTE[3]
    for _, selected_mode, selected_engine, backend in ROUTES:
        if (mode, engine) == (selected_mode, selected_engine):
            return backend
    raise ValueError("Not an admitted Arena product route")


def capabilities(mode):
    backend = require_route("symbolic", mode)
    available = native_runtime.available()
    return {"product": "BCE Arena", "mode": "explicit-symbolic", "engine": mode,
            "backend": backend, "native_available": available, "native_hold": None if available else NATIVE_HOLD,
            "workspace_format": "arena-v1", "capacity_max": 1024,
            "native_qualified": available, "model_service": False,
            "converter": False, "automatic_learning": False,
            "pages": list(PAGES), "routes": {"GET": sorted(GET), "POST": sorted(POST)}}


def server(store, port, upstream_server, mode, theme_js, theme_css):
    backend = require_route("symbolic", mode)
    if store.engine != backend:
        raise ValueError("Arena selected runtime does not match Store")
    h = upstream_server(store, port)
    Base = h.RequestHandlerClass
    # Deliberately static mode label. No token, filesystem path or user data.
    label = json.dumps("Arena · " + backend)
    mode_js = ("\n;(()=>{const h=document.querySelector('header');if(!h)return;"
               "const e=document.createElement('span');e.className='arena-mode';"
               "e.textContent=" + label + ";h.append(e)})();\n").encode()
    mode_css = b"\n.arena-mode{font-size:12px;color:var(--muted);white-space:nowrap}\n"

    class Handler(Base):
        def do_GET(self):
            if not self.allowed():
                return self.send({}, 403)
            if self.path not in GET:
                return self.send({"error": "Not in Arena symbolic scope"}, 404)
            if self.path == "/arena-info":
                return self.send(capabilities(mode))
            return super().do_GET()

        def do_POST(self):
            if not self.allowed():
                return self.send({}, 403)
            if self.path not in POST:
                return self.send({"error": "Not in Arena symbolic scope"}, 404)
            return super().do_POST()  # Existing session, origin, schema and approval checks.

        def send(self, data, code=200, typ="application/json"):
            if code == 200 and isinstance(data, bytes):
                if typ.startswith("text/javascript") and self.path in GET:
                    data += b"\n" + theme_js + mode_js
                elif self.path == "/studio.css" and typ.startswith("text/css"):
                    data += theme_css + mode_css
            return super().send(data, code, typ)

    h.RequestHandlerClass = Handler
    return h


def converter_server(adapter, port, upstream_server, html, js, css, *, prefix="/converter"):
    """Reuse R2 host/session/origin/CSP and HTTP transport, without a symbolic Store."""
    import re
    import socket
    import sqlite3

    h = upstream_server(None, port)
    Base = h.RequestHandlerClass
    routes = {prefix + "/" + op: op for op in adapter.operations}
    # Only the existing neural/convert route gets the diagnostic export.
    history = None
    if prefix == "/converter":
        from alpha import telemetry
        history = telemetry.OperationHistory()

    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("duplicate key")
            obj[key] = value
        return obj

    class Handler(Base):
        def do_GET(self):
            if not self.allowed():
                return self.send({}, 403)
            if self.path == "/":
                # Request the existing evolution-session shell, then substitute
                # only our static shell; its token is the one authorized() checks.
                self.converter_shell = True
                self.path = "/evolution"
                return super().do_GET()
            if self.path == prefix + ".js":
                return self.send(js, typ="text/javascript; charset=utf-8")
            if self.path == prefix + ".css":
                return self.send(css, typ="text/css; charset=utf-8")
            if self.path == prefix + "-diagnostics" and history is not None:
                if not self.authorized():
                    return self.send({}, 403)
                return self.send(history.archive(), typ="application/zip")
            if self.path == prefix + "-state":
                if not self.authorized():
                    return self.send({}, 403)
                try:
                    return self.send(adapter.state())
                except (ValueError,TypeError,KeyError,OSError,RuntimeError,sqlite3.Error):
                    return self.send({"status":"REFUSED","truth":None},400)
            return self.send({"error": "Not in selected Arena mode"}, 404)

        def send(self, data, code=200, typ="application/json"):
            if getattr(self, "converter_shell", False) and code == 200 and isinstance(data, bytes):
                token = re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"', data)
                if token is None:
                    return super().send({"error": "Arena session unavailable"}, 503)
                data = html.replace(b"__SESSION_TOKEN__", token[1])
            return super().send(data, code, typ)

        def do_POST(self):
            if not self.authorized() or self.headers.get_all("Origin") != [
                    "http://127.0.0.1:%d" % self.server.server_port]:
                return self.send({}, 403)
            if self.path not in routes:
                return self.send({"error": "Not in selected Arena mode"}, 404)
            monitor = telemetry.OperationMonitor(getattr(adapter,"mode",None),routes[self.path]) if history is not None else None
            try:
                lengths = self.headers.get_all("Content-Length") or []
                if (self.headers.get_all("Content-Type") != ["application/json"] or
                    self.headers.get_all("Transfer-Encoding") or len(lengths) != 1 or
                    not re.fullmatch(r"[0-9]{1,5}", lengths[0]) or
                    not 1 <= int(lengths[0]) <= 16384):
                    raise ValueError("request envelope")
                raw = self.rfile.read(int(lengths[0]))
                if len(raw) != int(lengths[0]):
                    raise ValueError("incomplete body")
                def no_constant(_):
                    raise ValueError("nonfinite JSON")
                body = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=no_constant)
                if monitor is not None:
                    monitor.phase("REQUEST_DECODE")
                data = adapter.call(routes[self.path], body)
                if monitor is not None:
                    monitor.phase("ADAPTER_EXECUTION")
                    report = monitor.finish("COMPLETED", data)
                    history.append(report)
                    data = dict(data, operation_diagnostics=report)
                code = 200
            except (ValueError, TypeError, KeyError, OSError, RuntimeError,
                    sqlite3.Error, socket.timeout, RecursionError) as exc:
                # The local technical receipt is redacted by existing C20 policy.
                receipt = getattr(exc, "receipt", {})
                data = {"status": "REFUSED", "truth": None,
                        "error": "Request refused by Arena or existing converter admission"}
                # Fixed reason identifiers only; never export paths or raw errors.
                cause = {"linked destination ancestor refused": "DESTINATION_NONCANONICAL",
                         "destination exists or aliases source": "DESTINATION_OCCUPIED_OR_ALIAS",
                         "destination directory changed": "DESTINATION_IDENTITY_CHANGED",
                         "destination exists at publication": "DESTINATION_PUBLICATION_COLLISION"}.get(str(exc))
                if cause:
                    data["failure_hint"] = cause
                if receipt:
                    data["receipt"] = adapter.redact(receipt)
                if monitor is not None:
                    # If request decode failed this is the only recorded phase.
                    phase = "ADAPTER_EXECUTION" if monitor.phases else "REQUEST_DECODE"
                    monitor.phase(phase)
                    report = monitor.finish("REFUSED",data)
                    history.append(report)
                    data["operation_diagnostics"] = report
                code = 400
            finally:
                # The sampler must not survive unexpected adapter failures.
                if monitor is not None and monitor.sampler is not None:
                    monitor.sampler.stop_event.set()
            return self.send(data, code)

    h.RequestHandlerClass = Handler
    return h

"""Arena HTTP boundary: existing R2 handlers and store, explicit product scope."""
import json

PAGES = ("/", "/evolution", "/cognition", "/imagination", "/plasticity")
GET = frozenset(PAGES + ("/studio.js", "/studio.css", "/evolution.js",
    "/cognition.js", "/imagination.js", "/plasticity.js", "/state", "/history",
    "/export", "/imagination-state", "/plasticity-state", "/plasticity-export",
    "/arena-info"))
POST = frozenset(("/preview", "/commit", "/query", "/revoke", "/navigate",
    "/inspect-cell", "/restore-preview", "/restore", "/page", "/clues",
    "/execute", "/imagine", "/consolidate-preview", "/consolidate", "/reuse",
    "/cascade-preview", "/cascade", "/bundle-preview", "/bundle-import"))


def capabilities(mode):
    return {"product": "BCE Arena", "mode": "explicit-symbolic", "engine": mode,
            "workspace_format": "arena-v1", "capacity_max": 1024,
            "native_qualified": False, "model_service": False,
            "converter": False, "automatic_learning": False,
            "pages": list(PAGES), "routes": {"GET": sorted(GET), "POST": sorted(POST)}}


def server(store, port, upstream_server, mode, theme_js, theme_css):
    h = upstream_server(store, port)
    Base = h.RequestHandlerClass
    # Deliberately static mode label. No token, filesystem path or user data.
    label = json.dumps("Arena · " + ("Rust native" if mode == "native" else "Python reference"))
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

"""BCE Arena source/installed launcher; explicit modes and no fallback.

B01 installer entrypoint: --data DIR --engine native|reference --no-browser --port 0.
The existing R2 Store and HTTP service are reused, not replaced.
"""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import threading
import time
import webbrowser

APP = Path(__file__).resolve().parent
REPO = APP.parent
# The Windows embedded runtime may omit the script directory from sys.path.
sys.path.insert(0, str(APP))
packaged_core = REPO / "installer" / "install_core.py"
source_core = REPO / "research" / "mb2-neural" / "c25" / "install_core.py"
core_paths = [p for p in (packaged_core, source_core) if p.is_file()]
if len(core_paths) != 1:
    raise RuntimeError("Require one C25B installer source location")
sys.path.insert(0, str(core_paths[0].parent))
import install_core as core
import arena_service
import arena_workspace
import second_brain
import native_runtime

PINS = APP / "pins.json"


def verified_sources():
    candidates = [p for p in (APP, REPO / "research" / "bce-executable-memory")
                  if (p / "BCE-022-R2" / "plasticity_r2.py").is_file()]
    core.require(len(candidates) == 1, "Require one Arena source layout")
    root = core.safe_dir(candidates[0])
    core.require(core.no_link(PINS).st_size <= 65536, "Arena pin manifest cap")
    pins = json.loads(PINS.read_bytes())
    core.require(isinstance(pins, dict) and len(pins) == 29, "Arena pin inventory")
    for name, metadata in pins.items():
        path = root / core.relpath(name)
        core.safe_dir(path.parent)
        st = core.no_link(path)
        core.require(type(metadata) is dict and set(metadata) == {"size", "sha256"}
                     and type(metadata["size"]) is int and st.st_size == metadata["size"]
                     and core.sha(metadata["sha256"]), "Arena source size/identity: " + name)
        core.require(hashlib.sha256(path.read_bytes()).hexdigest() == metadata["sha256"],
                     "Arena source digest mismatch: " + name)
    # Only import after checking the exact source inventory.
    sys.path.insert(0, str(root / "BCE-022-R2"))
    from plasticity_r2 import Store, server
    return root, Store, server


def ready(port, mode):
    """Readiness is a real UI and authenticated state read, not process creation."""
    expected = arena_service.require_route("symbolic", mode)
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", "/")
        r = conn.getresponse(); page = r.read(65536)
        token = re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"', page)
        core.require(r.status == 200 and token is not None, "Arena UI not ready")
        conn.request("GET", "/state", headers={"X-BCE-Session": token[1].decode("ascii")})
        r = conn.getresponse(); state = json.loads(r.read(2*1024*1024))
        core.require(r.status == 200 and state.get("engine") == expected
                     and core.sha(state.get("revision")), "Arena store not ready")
        return {"engine": expected, "revision": state["revision"], "active": state["active"]}
    finally:
        conn.close()


def run(workspace, mode, port, no_browser, selftest=False, *, stop=None):
    arena_service.require_route("symbolic", mode)
    exe = native_runtime.require_exe(APP) if mode == "native" else None
    root, Store, upstream_server = verified_sources()
    theme_js = (root / "BCE-023" / "theme.js").read_bytes()
    theme_css = (root / "BCE-023" / "theme.css").read_bytes()
    with arena_workspace.session(workspace, protected=(REPO, root)) as data:
        with Store(data, exe) as store:
            with arena_service.server(second_brain.OwnedArena(store, data, arena_workspace.OWNER), port, upstream_server, mode, theme_js, theme_css) as service:
                thread = threading.Thread(target=service.serve_forever, daemon=True)
                thread.start()
                try:
                    state = ready(service.server_port, mode)
                    url = "http://127.0.0.1:%d/" % service.server_port
                    print("BCE READY " + url, flush=True)
                    if selftest:
                        # Only called with a fresh disposable workspace. No import or commit.
                        print("BCE SELFTEST " + json.dumps(state, sort_keys=True), flush=True)
                        return 0
                    if not no_browser:
                        try:
                            webbrowser.open(url)
                        except Exception:
                            print("Open verified URL manually: " + url, flush=True)
                    print("BCE Arena: " + state["engine"] + "; Ctrl+C stops service", flush=True)
                    while thread.is_alive():
                        if stop is not None and stop.is_set():
                            return 0
                        thread.join(.25)
                    raise RuntimeError("Arena HTTP service ended unexpectedly")
                except KeyboardInterrupt:
                    return 0
                finally:
                    service.shutdown()
                    thread.join(10)
                    core.require(not thread.is_alive(), "Arena service did not stop")


def converter_ready(port, mode, expected):
    """Authenticated readiness for the selected source-only mode and digest."""
    backend = arena_service.require_route(mode)
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET", "/")
        response = conn.getresponse(); page = response.read(65536)
        token = re.search(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"', page)
        core.require(response.status == 200 and token is not None, "converter UI not ready")
        conn.request("GET", "/fcr-state" if mode == "fcr015" else "/converter-state",
                     headers={"X-BCE-Session": token[1].decode("ascii")})
        response = conn.getresponse(); state = json.loads(response.read(65536))
        if mode == "fcr015":
            core.require(response.status == 200 and state["mode"] == mode and
                         state["engine"] == backend and state["status"] == "STRUCTURED_EXPERIMENTAL"
                         and state["second_brain"]["namespace"] == "fcr015-structured"
                         and state["source_sha256"] == expected, "FCR015 not ready")
            return
        digest_field = "source_sha256" if mode == "gguf" else "brain_sha256"
        status = "INSPECTION_REQUIRED" if mode == "gguf" else "LOADED_EXPERIMENTAL"
        core.require(response.status == 200 and state["mode"] == mode and
                     state[digest_field] == expected and
                     state["status"] == status and state["engine"] == backend, "converter not ready")
        return state
    finally:
        conn.close()


def run_converter(workspace, mode, port, no_browser, brain, expected, profile, create, budget, target=None, *, stop=None):
    arena_service.require_route(mode)
    def phase(name):
        if stop is not None:
            print("BCE PHASE " + name, flush=True)
    phase("verify_sources")
    _, _, upstream = verified_sources()
    import arena_converter as converter
    if packaged_core.is_file():
        converter.installed_scope()
    phase("import_converter")
    if mode == "fcr015":
        import arena_fcr
        phase("open_profile")
        context=arena_fcr.session(workspace,create)
    else:
        product, redact = converter.source_product()
        phase("open_profile")
        if mode == "gguf":
            target = converter.selected_target(workspace, brain, target)
        context=converter.session(workspace, mode, profile, create, budget, product, brain, expected)
    with context as p:
        phase("create_adapter")
        if mode == "fcr015":
            adapter=p
            expected=p.pins
        else:
            adapter = (converter.ConversionAdapter(product, p, brain, expected, target, redact)
                       if mode == "gguf" else converter.Adapter(mode, product, p, brain, expected, redact))
        prefix = "fcr" if mode == "fcr015" else "converter"
        assets = []
        for name in (prefix+".html", prefix+".js", prefix+".css"):
            path = APP / name
            core.require(core.no_link(path).st_size <= 65536, "converter UI cap")
            assets.append(path.read_bytes())
        phase("bind_http")
        with arena_service.converter_server(adapter, port, upstream, *assets, prefix="/"+prefix) as service:
            thread = threading.Thread(target=service.serve_forever, daemon=True)
            thread.start()
            try:
                phase("authenticate_http")
                converter_ready(service.server_port, mode, expected)
                core.require(stop is None or not stop.is_set(), "supervisor stopped before readiness")
                phase("ready")
                if stop is not None:
                    import faulthandler
                    faulthandler.cancel_dump_traceback_later()
                url = "http://127.0.0.1:%d/" % service.server_port
                print("BCE READY " + url, flush=True)
                if not no_browser:
                    try:
                        webbrowser.open(url)
                    except Exception:
                        print("Open verified URL manually: " + url, flush=True)
                print("BCE Arena: " + mode + " experimental; Ctrl+C stops service", flush=True)
                while thread.is_alive():
                    if stop is not None and stop.is_set():
                        return 0
                    thread.join(.25)
                raise RuntimeError("Arena converter HTTP service ended unexpectedly")
            except KeyboardInterrupt:
                return 0
            finally:
                service.shutdown()
                thread.join(10)
                core.require(not thread.is_alive(), "Arena converter service did not stop")


def _wait_parent_pipe(stream):
    # On Windows, avoid a CRT descriptor lock held throughout a blocking
    # os.read(stdin). Other native extensions may inspect the stdio descriptors
    # during import. ReadFile blocks the OS pipe, not the CRT descriptor.
    if os.name == "nt":
        import ctypes as c
        from ctypes import wintypes as w
        import msvcrt
        handle = msvcrt.get_osfhandle(stream.fileno())
        read = c.WinDLL("kernel32", use_last_error=True).ReadFile
        read.argtypes = [w.HANDLE, c.c_void_p, w.DWORD, c.POINTER(w.DWORD), c.c_void_p]
        read.restype = w.BOOL
        buffer = c.create_string_buffer(1)
        count = w.DWORD()
        read(handle, buffer, 1, c.byref(count), None)
    else:
        os.read(stream.fileno(), 1)


def supervisor_stop(stream):
    """Private parent pipe: EOF/any data requests normal service shutdown."""
    stop = threading.Event()
    def watch():
        try:
            _wait_parent_pipe(stream)
        except OSError:
            pass
        finally:
            stop.set()
    threading.Thread(target=watch, daemon=True).start()
    return stop


def main(argv=None):
    p = argparse.ArgumentParser(description="BCE Arena explicit symbolic or experimental converter mode")
    choice = p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--data", type=Path, help="existing separate workspace directory")
    choice.add_argument("--selftest", action="store_true", help="readiness in a disposable workspace")
    p.add_argument("--product-mode", choices=("symbolic", "c17", "hybrid", "gguf", "fcr015"), default="symbolic")
    p.add_argument("--engine", choices=("native", "reference"))
    p.add_argument("--brain", type=Path)
    p.add_argument("--brain-sha")
    p.add_argument("--source", type=Path)
    p.add_argument("--source-sha")
    p.add_argument("--target", type=Path)
    p.add_argument("--profile")
    p.add_argument("--create-profile", action="store_true")
    p.add_argument("--budget-mib", type=int)
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--supervised", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--stop-handles", nargs=2, type=int, help=argparse.SUPPRESS)
    a = p.parse_args(argv)
    if not 0 <= a.port <= 65535:
        p.error("invalid port")
    gguf = (a.source, a.source_sha, a.target)
    if a.product_mode == "symbolic":
        if not a.engine or any(v is not None for v in (a.brain, a.brain_sha, a.profile, a.budget_mib, *gguf)) or a.create_profile:
            p.error("symbolic mode needs --engine; converter options forbidden")
    elif a.product_mode == "fcr015":
        if a.selftest or a.engine or any(v is not None for v in (a.brain,a.brain_sha,a.profile,a.budget_mib,*gguf)):
            p.error("FCR015 needs --data and optional --create-profile only")
    elif a.product_mode == "gguf":
        if a.selftest or a.engine or a.brain or a.brain_sha or not all((*gguf, a.profile)):
            p.error("gguf mode needs --data, --source, --source-sha, --target and --profile only")
    elif a.selftest or a.engine or any(v is not None for v in gguf) or not all((a.brain, a.brain_sha, a.profile)):
        p.error("converter mode needs --data, --brain, --brain-sha and --profile; no --engine or --selftest")
    try:
        arena_service.require_route(a.product_mode, a.engine)
    except ValueError as exc:
        p.error(str(exc))
    if packaged_core.is_file() and (a.supervised or a.product_mode != "symbolic"):
        try:
            import arena_converter
            arena_converter.installed_scope()
        except (OSError, ValueError, ImportError) as exc:
            p.error("installed converter scope refused: " + str(exc))
    if a.supervised and (a.selftest or not a.no_browser or a.port != 0):
        p.error("supervision requires --no-browser and automatic port")
    if a.stop_handles and (os.name != "nt" or not a.supervised or a.product_mode == "symbolic"):
        p.error("private Windows converter supervision only")
    if os.name == "nt" and a.supervised and a.product_mode != "symbolic" and not a.stop_handles:
        p.error("Windows converter supervision requires private kernel handles")
    if a.supervised and a.product_mode != "symbolic":
        import faulthandler
        faulthandler.dump_traceback_later(20, repeat=False)
    try:
        if a.stop_handles:
            import win_supervision
            stop = win_supervision.child_stop(a.stop_handles)
        else:
            stop = supervisor_stop(sys.stdin.buffer) if a.supervised else None
        if a.product_mode != "symbolic":
            source, expected = (a.source, a.source_sha) if a.product_mode == "gguf" else (a.brain, a.brain_sha)
            return run_converter(a.data, a.product_mode, a.port, a.no_browser, source,
                                 expected, a.profile, a.create_profile,
                                 4 if a.budget_mib is None else a.budget_mib, a.target, stop=stop)
        if a.selftest:
            with tempfile.TemporaryDirectory(prefix="bce-arena-selftest-") as tmp:
                return run(Path(tmp), a.engine, a.port, True, selftest=True)
        return run(a.data, a.engine, a.port, a.no_browser, stop=stop)
    except (OSError, ValueError, RuntimeError, ImportError) as exc:
        print("BCE HOLD: " + str(exc), file=sys.stderr, flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

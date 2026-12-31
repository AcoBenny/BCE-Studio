"""Experimental, one private owner, existing portable shutdown and cleanup route."""
import argparse
import os
from pathlib import Path
import platform
import struct
from types import SimpleNamespace
import sys

HERE = Path(__file__).absolute().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))


def serve(original, gateway, scope, model, manifest, port):
    from g21_portable_controller import Controller
    from portable_manifest import need, safe_chain
    from g21_portable_store import Store

    class SessionACL(original.WindowsACL):
        def new_root(self, parent):
            need(parent == scope.sessions and scope.session is None, "HOLD_SESSION_ROOT")
            scope.layout()
            scope.session = super().new_root(parent)
            scope.layout()
            return scope.session

    class Server(original.DeliveryServer):
        def capabilities(self):
            data = super().capabilities()
            need(data["roles"] == ["Rapid"], "HOLD_ROLE")
            data.update(delivery="BCE_PORTABLE_CPU_EXPERIMENTAL", repeated_turns=True,
                        auto_role=False, policy_promotion=False)
            return data

    def controller(**kw):
        need(kw["workspace"] == scope.session/"workspace" and kw["runtime_root"] == ROOT,
             "HOLD_WORKSPACE")
        return Controller(scope=scope, **kw)

    interface = SimpleNamespace(Controller=controller, backend=gateway.backend,
                                cold=gateway.cold, verify_sources=gateway.verify_sources)
    args = SimpleNamespace(headless=True, native_check=False, state_parent=scope.sessions,
                           rapid=str(model), mediu=None, complex=None, port=port)
    # The original run retains credential handling, server close and original cleanup.
    launch = gateway.bind_function(original.run, e=interface, WindowsACL=SessionACL,
                                   DeliveryServer=Server)
    code = launch(args, manifest)
    if scope.session is not None:
        safe_chain(scope.session)
        try:
            scope.session.lstat()
        except FileNotFoundError:
            scope.session = None
        else:
            raise ValueError("HOLD_SESSION_RESIDUE")
    scope.layout()
    Store(scope).unchanged()
    return code


def probe(original, path):
    from portable_manifest import need
    port, key, _ = original.read_credential(original.WindowsACL(), path, "API")
    status, models = original.call(port, key, "GET", "/v1/models")
    need(status == 200 and models["object"] == "list"
         and [r["id"] for r in models["data"]] == ["Rapid"], "HOLD_MODELS")
    status, cap = original.call(port, key, "GET", "/v1/bce/capabilities")
    need(status == 200 and cap["delivery"] == "BCE_PORTABLE_CPU_EXPERIMENTAL"
         and cap["schema"] == "BCE-GENESIS-G16.8R-1" and cap["device"] == "CPU"
         and cap["tools"] == "UNSUPPORTED" and cap["stream"] is True
         and cap["persistent"] is False and cap["repeated_turns"] is True
         and cap["admission"] == "ORIGINAL_PER_REQUEST" and cap["policy_promotion"] is False
         and cap["roles"] == ["Rapid"] and cap["stopping"] is False, "HOLD_CAPABILITIES")
    print("BCE_PORTABLE_PROBE=CONFIGURED_NOT_ADMITTED", flush=True)
    return 0


def main():
    from portable_manifest import need, verify, safe_chain
    need(os.name == "nt" and struct.calcsize("P") == 8 and sys.version_info[:2] == (3,12) and platform.machine().lower() in ("amd64","x86_64")
         and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
         and Path(sys.executable).absolute() == ROOT/"runtime"/"python.exe", "HOLD_HOST")
    manifest = verify(ROOT)
    import portable_service as original
    from g21_portable_scope import Scope, known_folder
    cli = argparse.ArgumentParser(allow_abbrev=False)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--probe", type=Path)
    mode.add_argument("--stop", type=Path)
    cli.add_argument("--rapid")
    cli.add_argument("--port", type=int, default=0)
    args = cli.parse_args()
    os.environ.pop("BCE_HARNESS_TOKEN", None)
    if args.probe or args.stop:
        path = args.probe or args.stop
        original.exact_session_path(path, "API" if args.probe else "OWNER")
        need(not args.rapid and not args.port and path.parent.parent ==
             known_folder()/"BCE-Genesis-PortableCPU"/"sessions", "HOLD_SESSION_PARENT")
        return probe(original, path) if args.probe else original.owner_stop(path)
    need(0 <= args.port <= 65535, "HOLD_PORT")
    selected = args.rapid or input("Rapid GGUF (absolute local path) ").strip().strip('"')
    model = Path(selected)
    safe_chain(model)
    need(model.is_file() and model.suffix.lower() == ".gguf" and len(model.drive) == 2,
         "HOLD_MODEL_PATH")
    scope = Scope().open(ROOT, model)
    try:
        return serve(original, original.e, scope, model, manifest, args.port)
    finally:
        scope.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        print("HOLD_PORTABLE_CPU", file=sys.stderr)
        raise SystemExit(2)

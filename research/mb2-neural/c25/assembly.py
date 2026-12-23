"""C25 single-candidate composition. No compiler invocation, download or CI.
All inputs are prebuilt externally authorized outputs or synthetic fixtures.
An externally trusted receipt digest is required for install; it is not R2.
"""
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import sys
import install_core as core
import package_inventory as inventory

SCHEMA = "BCE-C25-CANDIDATE-1"
SCOPE_NAME = "c25-scope.json"
# Shared policy is imported from the Studio source path by the caller when
# sealing; verify the exact bytes independently through the candidate receipt.
SIBLINGS = ("BCE-FCR003", "BCE-FCR004", "BCE-FCR005", "BCE-FCR006",
            "BCE-FCR008", "BCE-FCR012", "BCE-FCR013", "BCE-FCR014")
WRAPPER = "BCE-Installer.exe"
FILES = {"payload", WRAPPER, "inventory.json", "manifest.json", "candidate.json"}
EXCLUDED_PARTS = {"c20-fixture", "models", "model", "profiles", "c20-profiles", "c9"}
EXCLUDED_SUFFIXES = {".gguf", ".bcebrain", ".safetensors", ".pt", ".pth", ".onnx",
                     ".ckpt", ".db", ".sqlite", ".zip"}


def scope_module():
    # Normal repo layout / PyInstaller hidden import; same canonical policy used
    # by Studio itself. No fallback to a different policy.
    if not getattr(sys, "frozen", False):
        engine=Path(__file__).resolve().parents[2]/"bce-executable-memory/BCE-FCR015"
        if engine.is_dir():sys.path.insert(0,str(engine))
    import c25_scope
    return c25_scope


def recipe(repo, output, python):
    """Return inert command vectors for a future single authorized Windows build."""
    repo, output = Path(repo), Path(output)
    engine = repo / "research/bce-executable-memory/BCE-FCR015"
    here = repo / "research/mb2-neural/c25"
    common = [str(python), "-m", "PyInstaller", "--clean", "--noconfirm", "--noupx"]
    studio = common + ["--onedir", "--name", "BCE-Studio", "--distpath", str(output/"studio"),
                       "--workpath", str(output/"studio-work"), "--specpath", str(output/"studio-spec"),
                       "--paths", str(engine), "--collect-all", "encodings", "--collect-binaries", "numpy"]
    for s in SIBLINGS:
        studio += ["--paths", str(engine.parent/s)]
    # Retain historical code dependencies used to initialize the full GUI. Excluded
    # route code may still be frozen; no C9 model or fixture is copied.
    for m in ("c25_scope", "studio_product", "studio_workflow", "studio_help", "studio_view_state",
              "ctypes.wintypes", "sqlite3", "numpy._core._multiarray_umath", "legion",
              "gguf_inspector", "brain_container", "llama_decoder", "neural_generation",
              "adaptive_decoder", "studio_rights", "operation_report"):
        studio += ["--hidden-import", m]
    studio += [str(engine/"studio.py")]
    wrapper = common + ["--onefile", "--name", "BCE-Installer", "--distpath", str(output/"wrapper"),
                        "--workpath", str(output/"wrapper-work"), "--specpath", str(output/"wrapper-spec"),
                        "--paths", str(engine), "--paths", str(here), "--hidden-import", "c25_scope",
                        str(here/"windows_installer.py")]
    return {"status": "NOT_AUTHORIZED_NOT_RUN", "studio": studio, "wrapper": wrapper}


def allowed_file(name):
    p = core.relpath(name)
    parts = {x.casefold() for x in p.parts}
    if len(p.parts) >= 2 and tuple(x.casefold() for x in p.parts[:2]) == ("app", "native"):
        core.require(name in {"app/native/engine.exe", "app/native/qualification.json",
                              "app/native/NOTICES.txt", "app/native/build.json"}, "unexpected AR02 native payload")
    # Python standard library base_library.zip is the only allowed ZIP.
    core.require(not parts & EXCLUDED_PARTS and
                 (p.suffix.lower() not in EXCLUDED_SUFFIXES or p.name == "base_library.zip"),
                 "excluded payload artifact: "+name)
    return p


def check_native_payload(payload):
    app = payload/"app"
    if not os.path.lexists(app/"native") and not os.path.lexists(app/"native-product.json"):
        return
    # Load the verifier from trusted assembler source, never from candidate code.
    import importlib.util
    verifier = Path(__file__).resolve().parents[3]/"app"/"native_runtime.py"
    spec = importlib.util.spec_from_file_location("ar02_payload_verifier", verifier)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.verify(app, windows=False)

def check_scope(payload):
    p = payload / SCOPE_NAME
    core.require(core.file_hash(p)[1] == core.digest(scope_module().RAW), "scope mismatch")


def seal_payload(payload):
    """Create-only scope + legacy inner manifest on fresh, unsealed output.
    No auto-review: obtain actual inventory and rights approval AFTER sealing.
    """
    payload = core.safe_dir(payload)
    core.require(not os.path.lexists(payload/SCOPE_NAME) and
                 not os.path.lexists(payload/"studio-manifest.json"), "already sealed")
    entries = {}
    for parent, dirs, files in os.walk(payload, followlinks=False):
        for d in dirs:
            core.no_link(Path(parent)/d, directory=True)
        for f in files:
            p = Path(parent)/f
            name = p.relative_to(payload).as_posix()
            allowed_file(name)
            entries[name] = core.file_hash(p)[1]
    check_native_payload(payload)
    core.require("BCE-Studio.exe" in entries, "Studio missing")
    with (payload/SCOPE_NAME).open("xb") as f:
        f.write(scope_module().RAW)
    entries[SCOPE_NAME] = core.digest(scope_module().RAW)
    with (payload/"studio-manifest.json").open("xb") as f:
        f.write(core.canonical(entries))


def verify_payload(payload, raw, expected, version):
    manifest = inventory.prepare(payload, raw, expected, version)
    obj = core.parse_manifest(manifest, core.digest(manifest))
    for f in obj["files"]:
        allowed_file(f["path"])
        core.require(f["role"] != "legacy-runtime", "legacy payload role excluded")
    check_scope(payload)
    check_native_payload(payload)
    return manifest


def read_limited(path):
    core.require(core.no_link(path).st_size <= core.MAX_MANIFEST, "metadata cap")
    return path.read_bytes()


def verify_candidate(root, expected):
    root = core.safe_dir(root)
    core.require({p.name for p in root.iterdir()} == FILES, "unexpected candidate entries")
    raw = read_limited(root/"candidate.json")
    core.require(core.sha(expected) and core.digest(raw) == expected, "candidate identity")
    obj = json.loads(raw)
    core.require(isinstance(obj, dict) and set(obj) == {"schema", "status", "version", "source_commit",
                 "inventory_sha256", "manifest_sha256", "wrapper_sha256", "scope_sha256"}
                 and obj["schema"] == SCHEMA and obj["status"] == "EXPERIMENTAL_HOLD_REFERENCE"
                 and core.canonical(obj) == raw and isinstance(obj["source_commit"], str)
                 and re.fullmatch(r"[a-f0-9]{40}", obj["source_commit"]), "candidate schema")
    core.version(obj["version"])
    core.require(all(core.sha(obj[k]) for k in ("inventory_sha256", "manifest_sha256",
                 "wrapper_sha256", "scope_sha256")), "candidate digest fields")
    core.require(obj["scope_sha256"] == core.digest(scope_module().RAW), "scope changed")
    manifest = verify_payload(root/"payload", read_limited(root/"inventory.json"),
                              obj["inventory_sha256"], obj["version"])
    core.require(core.digest(manifest) == obj["manifest_sha256"] and
                 read_limited(root/"manifest.json") == manifest, "manifest mismatch")
    core.require(core.file_hash(root/WRAPPER)[1] == obj["wrapper_sha256"], "wrapper mismatch")
    return obj, manifest


def assemble(payload, wrapper, inventory_raw, inventory_sha, wrapper_sha, version, source_commit, out):
    """Create-only candidate directory from one reviewed input set; no release/build."""
    payload = core.safe_dir(payload)
    wrapper, out = Path(wrapper).absolute(), Path(out).absolute()
    core.safe_dir(out.parent)
    core.require(not os.path.lexists(out) and not out.is_relative_to(payload)
                 and not payload.is_relative_to(out), "fresh separate candidate required")
    core.require(not wrapper.is_relative_to(payload) and core.sha(wrapper_sha)
                 and core.file_hash(wrapper)[1] == wrapper_sha, "wrapper identity")
    core.require(isinstance(source_commit, str) and re.fullmatch(r"[a-f0-9]{40}", source_commit),
                 "source commit identity")
    manifest = verify_payload(payload, inventory_raw, inventory_sha, version)
    obj = {"schema": SCHEMA, "status": "EXPERIMENTAL_HOLD_REFERENCE", "version": version,
           "source_commit": source_commit, "inventory_sha256": inventory_sha,
           "manifest_sha256": core.digest(manifest), "wrapper_sha256": wrapper_sha,
           "scope_sha256": core.digest(scope_module().RAW)}
    raw = core.canonical(obj)
    with tempfile.TemporaryDirectory(prefix=".c25-assembly-", dir=out.parent) as tmp:
        stage = Path(tmp)/"candidate"
        stage.mkdir()
        shutil.copytree(payload, stage/"payload", symlinks=True)
        shutil.copyfile(wrapper, stage/WRAPPER)
        for name, data in (("inventory.json", inventory_raw), ("manifest.json", manifest), ("candidate.json", raw)):
            (stage/name).write_bytes(data)
        verify_candidate(stage, core.digest(raw))
        core.require(not os.path.lexists(out), "candidate exists")
        stage.rename(out)
    return core.digest(raw)



def attach_arena_installer(payload, source_directory=None):
    """Attach the exact Arena installer source set to a fresh payload.

    No build, download, manifest approval or C25 GUI scope change. Invoke only
    in a separately authorized packaging session, before the external C25B
    manifest review. Returned roles must be added to the full reviewed role map.
    Partial/foreign installer directories are preserved, never overwritten.
    """
    from installer_cli import INSTALLER_MODULES
    payload = core.safe_dir(payload)
    source = core.safe_dir(source_directory or Path(__file__).resolve().parent)
    core.require(not source.is_relative_to(payload) and
                 not payload.is_relative_to(source), "source/payload overlap")
    target = payload / "installer"
    core.require(not os.path.lexists(target), "installer directory already exists")
    inputs = {}
    for name in INSTALLER_MODULES:
        path = source / name
        core.require(core.no_link(path).st_size <= core.MAX_MANIFEST, "installer source cap")
        inputs[name] = path.read_bytes()
    target.mkdir()
    for name, raw in inputs.items():
        core.write_new(target / name, raw)
    return {"installer/" + name: "launcher" for name in INSTALLER_MODULES}


def attach_arena_application(payload, repo, *, converter=False, native=None, diagnostic=False):
    """Attach verified Arena source layout only; never build a runtime or engine.

    Use a separately authorized fresh payload. The returned roles must join the
    independently reviewed full C25B manifest, not serve as its approval.
    """
    repo, payload = core.safe_dir(repo), core.safe_dir(payload)
    core.require(not repo.is_relative_to(payload) and not payload.is_relative_to(repo),
                 "source/payload overlap")
    target = payload / "app"
    core.require(not os.path.lexists(target), "Arena app directory already exists")
    app = core.safe_dir(repo / "app")
    research = core.safe_dir(repo / "research" / "bce-executable-memory")
    raw = read_limited(app / "pins.json")
    pins = json.loads(raw)
    core.require(type(pins) is dict and len(pins) == 29, "Arena source inventory")
    contents = {}
    for name, metadata in pins.items():
        path = research / core.relpath(name)
        core.safe_dir(path.parent)
        size, checksum = core.file_hash(path)
        core.require(metadata == {"size": size, "sha256": checksum}, "Arena source pin mismatch")
        contents[name] = read_limited(path)
        core.require(len(contents[name]) == size and core.digest(contents[name]) == checksum,
                     "Arena source changed during read")
    for name in ("launch.py", "arena_service.py", "arena_workspace.py", "native_runtime.py", "second_brain.py"):
        contents[name] = read_limited(app / name)
    contents["pins.json"] = raw
    if native is True or (native is None and (app/"native-product.json").is_file()):
        import importlib.util
        spec = importlib.util.spec_from_file_location("ar02_source_verifier", Path(__file__).resolve().parents[3]/"app"/"native_runtime.py")
        verifier = importlib.util.module_from_spec(spec); spec.loader.exec_module(verifier)
        verifier.verify(app, windows=False)
        for name in ("native-product.json", *("native/"+x for x in verifier.FILES)):
            contents[name] = read_limited(app/name)
        verifier.verify(app, windows=False)
    if converter:
        # Explicit experimental Arena candidate; legacy frozen Studio policy
        # and reviewed distribution recipe remain unchanged.
        conv_raw = read_limited(app / "converter-pins.json")
        conv = json.loads(conv_raw)
        modules = set("adaptive_decoder brain_container brain_session c25_scope conversion_contracts gguf_inspector hybrid_cost hybrid_engine legion llama_decoder model_inventory model_plan neural_generation nli_operator operation_report progressive_compiler registry_validation resource_plan studio_product studio_rights".split())
        core.require(type(conv) is dict and set(conv) == {m + ".py" for m in modules},
                     "converter inventory")
        for name, metadata in conv.items():
            data = read_limited(research / "BCE-FCR015" / core.relpath(name))
            core.require(metadata == {"size": len(data), "sha256": core.digest(data)},
                         "converter source pin mismatch")
            contents["BCE-FCR015/" + name] = data
        for name in ("arena_converter.py", "start_center.py", "win_supervision.py",
                     "converter.html", "converter.js", "converter.css", "LICENSE.txt", "NOTICES.txt"):
            contents[name] = read_limited(app / name)
        contents["converter-pins.json"] = conv_raw
        contents["converter-scope.txt"] = b"BCE-ARENA-INSTALLED-CONVERTER-1:EXPERIMENTAL_HOLD_REFERENCE\n"
    if diagnostic:
        core.require(converter and native is True, "AR09 exact native and converter scope required")
        for name in ("diagnostic.py", "telemetry.py", "synthetic_fixture.py", "bootstrap-lock.json"):
            contents["alpha/"+name] = read_limited(app/"alpha"/name)
        contents["NOTICES.txt"] = read_limited(app/"alpha/PRODUCT-NOTICES.txt")
    # Raw pinned bytes, not historical theme-mutated copies. The service applies
    # the theme to responses. No artifact or native-runtime acquisition here.
    target.mkdir()
    for name, data in contents.items():
        path = target / core.relpath(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        core.write_new(path, data)
    check_native_payload(payload)
    return {"app/" + name: ("notice" if name in ("LICENSE.txt", "NOTICES.txt", "native/NOTICES.txt", "native/build.json", "native/qualification.json") else
                            "launcher" if name.endswith(".py") and "/" not in name
                            else "runtime") for name in contents}

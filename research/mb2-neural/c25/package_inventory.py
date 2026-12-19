"""C25A bridge from reviewed dependency inventory to install_core manifest.

No dependency discovery/download or approval inference. A trusted inventory hash
binds explicit file identities, component provenance and license evidence refs.
The reviewer must actually inspect rights and contents outside this helper.
"""
import json
import re
from pathlib import Path
import install_core as core

SCHEMA = "BCE-C25-INVENTORY-1"
REQUIRED = {"studio", "python", "numpy", "blas", "vcruntime", "tk", "notices"}
MAX = core.MAX_MANIFEST


def prepare(source, raw, expected, version):
    core.require(isinstance(raw, bytes) and len(raw) <= MAX and core.sha(expected)
                 and core.digest(raw) == expected, "inventory identity")
    obj = json.loads(raw)
    core.require(isinstance(obj, dict) and set(obj) == {"schema", "build", "components", "files"}
                 and obj["schema"] == SCHEMA and core.canonical(obj) == raw, "inventory schema")
    build = obj["build"]
    core.require(isinstance(build, dict) and set(build) == {"platform", "python", "numpy", "pyinstaller"}
                 and build["platform"] == "windows-x64"
                 and isinstance(build["python"], str) and re.fullmatch(r"3\.12\.\d+", build["python"])
                 and build["numpy"] == "2.2.6" and build["pyinstaller"] == "6.16.0",
                 "historical recipe pins; review any change separately")
    components = obj["components"]
    core.require(isinstance(components, dict) and REQUIRED <= set(components), "missing component")
    for name, c in components.items():
        core.require(isinstance(c, dict) and set(c) == {"version", "origin_sha256", "license_sha256"}
                     and isinstance(c["version"], str) and bool(c["version"].strip())
                     and core.sha(c["origin_sha256"]) and core.sha(c["license_sha256"]),
                     "component evidence missing: " + name)
    core.require(components["python"]["version"] == build["python"]
                 and components["numpy"]["version"] == build["numpy"], "component pin mismatch")
    files = obj["files"]
    core.require(isinstance(files, list) and 0 < len(files) <= core.MAX_FILES, "file count")
    roles, by_path, covered = {}, {}, set()
    for f in files:
        core.require(isinstance(f, dict) and set(f) == {"path", "bytes", "sha256", "role", "component"},
                     "inventory file schema")
        path = str(core.relpath(f["path"]))
        core.require(path not in roles and isinstance(f["component"], str)
                     and f["component"] in components and core.sha(f["sha256"])
                     and type(f["bytes"]) is int and f["bytes"] >= 0, "inventory file identity")
        roles[path] = f["role"]
        by_path[path] = f
        covered.add(f["component"])
    core.require(covered == set(components), "component without file")
    def has(component, pred):
        return any(f["component"] == component and pred(Path(p).name.lower()) for p, f in by_path.items())
    core.require("BCE-Studio.exe" in by_path and by_path["BCE-Studio.exe"]["component"] == "studio"
                 and "studio-manifest.json" in by_path and by_path["studio-manifest.json"]["component"] == "studio"
                 and has("python", lambda n: n == "python312.dll")
                 and has("numpy", lambda n: "multiarray" in n and n.endswith(".pyd"))
                 and has("blas", lambda n: "openblas" in n and n.endswith(".dll"))
                 and has("vcruntime", lambda n: n.startswith("vcruntime140") and n.endswith(".dll"))
                 and has("tk", lambda n: n.startswith("tcl") and n.endswith(".dll"))
                 and has("tk", lambda n: n.startswith("tk") and n.endswith(".dll"))
                 and has("notices", lambda n: n.endswith((".txt", ".md"))), "required payload dependency missing")
    result = core.make_manifest(source, version, roles)
    manifest = core.parse_manifest(result, core.digest(result))
    for f in manifest["files"]:
        reviewed = by_path[f["path"]]
        core.require((f["bytes"], f["sha256"]) == (reviewed["bytes"], reviewed["sha256"]),
                     "reviewed bytes changed: " + f["path"])
    # The frozen Studio historically reads this inner hash map on startup.
    inner = Path(source) / "studio-manifest.json"
    core.require(core.no_link(inner).st_size <= MAX, "inner manifest size")
    inner_obj = json.loads(inner.read_bytes())
    expected_inner = {f["path"]: f["sha256"] for f in manifest["files"]
                      if f["path"] != "studio-manifest.json"}
    core.require(inner_obj == expected_inner, "inner/outer manifest mismatch")
    return result

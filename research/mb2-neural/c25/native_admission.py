"""AR02c read-only preflight for an OWNER-LOCAL Rust candidate.

Not a launcher, approval authority, installer, or binary acquisition mechanism.
An externally authenticated review digest is required; this module never derives
approval from files found in custody. The production route remains closed.
"""
import json
from pathlib import Path
import re
import struct

import install_core as core

SCHEMA = "BCE-AR02C-OWNER-LOCAL-REVIEW-1"
LOCK = "bdbf853a8a18c38539c6b28eb692de90eebbec36ca42f03d8f047ccc08a867d6"
GENERATED = "1719f4ca9f41d903e42e87e0845760199b5f718b2384f45cb953b5089752ab6a"
PREFIX = "app/native/"
COMPONENT = "rust-native"
ROLES = {"engine.exe": "runtime", "admission.json": "notice", "NOTICES.txt": "notice"}
EVIDENCE = {"qualification.json", "rights.json", "custody.json", "NOTICES.txt"}
RECOVERY = {"invalid_tail", "raw_macro", "empty", "count_cap", "read_only",
            "fixture_authority", "revoked_tail", "sql_abort", "normal_duplicate",
            "precommit", "postcommit"}
MAX_EXE = 64 * 1024**2
SCOPE = "OWNER_LOCAL_EXPERIMENTAL_ONLY"


def read(path, cap=core.MAX_MANIFEST):
    core.safe_dir(path.parent)
    st = core.no_link(path)
    core.require(0 < st.st_size <= cap, "native evidence size")
    raw = path.read_bytes()
    core.require(len(raw) == st.st_size and core.file_hash(path) == (len(raw), core.digest(raw)),
                 "native evidence changed")
    return raw


def canonical_record(raw, keys):
    obj = json.loads(raw)
    core.require(type(obj) is dict and set(obj) == keys and core.canonical(obj) == raw,
                 "native review schema")
    return obj


def check_qualification(q, source, digest, size):
    """Check receipt bindings, not the authenticity of the reviewing party."""
    core.require(type(q) is dict and q.get("schema") == "BCE_AR02B_runner_receipt_v1"
                 and q.get("source") == source and q.get("runner_status") == "success"
                 and q.get("pe") == "x64 PE32+ PASS", "native qualification identity")
    b, s, p, r = (q.get(k) for k in ("build", "stage", "paired", "recovery"))
    core.require(all(type(v) is dict for v in (b, s, p, r)), "native qualification sections")
    core.require(b.get("sha256") == digest and b.get("bytes") == size
                 and b.get("lock_sha256") == LOCK
                 and core.digest(core.canonical(b.get("generated"))) == GENERATED,
                 "native build/source/lock identity")
    core.require(s.get("sha256") == digest and s.get("bytes") == size
                 and s.get("staged_links") == 1, "native stage identity")
    n, ref = p.get("native"), p.get("reference")
    core.require(p.get("sha256") == digest and p.get("status") == "PAIRED_FIXTURE_PASS_NOT_ADMITTED"
                 and type(n) is dict and type(ref) is dict
                 and n.get("engine") == "Rust native" and ref.get("engine") == "Python reference"
                 and type(n.get("semantic")) is dict and bool(n["semantic"])
                 and n["semantic"] == ref.get("semantic"), "native parity identity")
    core.require(r.get("exe_sha256") == digest and r.get("status") == "PASS_IN_SCOPE"
                 and r.get("count") == 11 and type(r.get("tests")) is list
                 and len(r["tests"]) == 11 and set(r["tests"]) == RECOVERY,
                 "native recovery identity")
    core.require(type(q.get("dependency_inventory")) is list and bool(q["dependency_inventory"])
                 and type(q.get("direct_imports")) is list and bool(q["direct_imports"]),
                 "native dependency evidence missing")


def check_pe(path, size, digest):
    core.require(0 < size <= MAX_EXE and core.no_link(path).st_size == size
                 and core.file_hash(path) == (size, digest),
                 "native executable identity")
    with path.open("rb") as f:
        h = f.read(64)
        core.require(len(h) == 64 and h[:2] == b"MZ", "native DOS header")
        offset = struct.unpack_from("<I", h, 60)[0]
        core.require(64 <= offset <= size-26, "native PE offset")
        f.seek(offset)
        pe = f.read(26)
        core.require(len(pe) == 26 and pe[:4] == b"PE\0\0"
                     and struct.unpack_from("<H", pe, 4)[0] == 0x8664
                     and struct.unpack_from("<H", pe, 24)[0] == 0x20b, "native PE x64 required")
    core.require(core.file_hash(path) == (size, digest), "native executable changed")


def reviewed_entries(custody_root, expected_review):
    """Read-only proposed C25 inventory rows. No copy, execution or admission.

    Caller must authenticate expected_review independently of this directory.
    Evidence stays in owner custody; only the redacted review, EXE and reviewed
    notices are proposed for a future owner-local payload.
    """
    core.require(core.sha(expected_review), "independent native review digest required")
    root = core.safe_dir(custody_root)
    core.require({p.name for p in root.iterdir()} == EVIDENCE | {"admission.json", "engine.exe"},
                 "native custody inventory")
    raw = read(root/"admission.json")
    core.require(core.digest(raw) == expected_review, "native review digest mismatch")
    a = canonical_record(raw, {"schema", "scope", "source_commit", "exe_sha256", "exe_bytes", "evidence"})
    digest, size, source = a["exe_sha256"], a["exe_bytes"], a["source_commit"]
    core.require(a["schema"] == SCHEMA and a["scope"] == SCOPE and core.sha(digest)
                 and type(size) is int and 0 < size <= MAX_EXE
                 and type(source) is str and re.fullmatch(r"[a-f0-9]{40}", source), "native review scope")
    refs = a["evidence"]
    core.require(type(refs) is dict and set(refs) == EVIDENCE and all(core.sha(v) for v in refs.values()),
                 "native review evidence inventory")
    blobs = {name: read(root/name) for name in sorted(EVIDENCE)}
    core.require(all(core.digest(blobs[k]) == v for k,v in refs.items()), "native evidence digest mismatch")
    check_qualification(json.loads(blobs["qualification.json"]), source, digest, size)
    rights = canonical_record(blobs["rights.json"],
        {"schema", "scope", "exe_sha256", "qualification_sha256", "notices_sha256",
         "internal_rights", "third_party_notices", "windows_runtime_closure"})
    core.require(rights == {"schema": "BCE-AR02C-RIGHTS-1", "scope": SCOPE,
                 "exe_sha256": digest, "qualification_sha256": refs["qualification.json"],
                 "notices_sha256": refs["NOTICES.txt"], "internal_rights": "REVIEWED",
                 "third_party_notices": "REVIEWED", "windows_runtime_closure": "REVIEWED"},
                 "native rights/redistributable review required")
    custody = canonical_record(blobs["custody.json"],
        {"schema", "scope", "exe_sha256", "exe_bytes", "qualification_sha256", "readback"})
    core.require(custody == {"schema": "BCE-AR02C-CUSTODY-1", "scope": SCOPE,
                 "exe_sha256": digest, "exe_bytes": size,
                 "qualification_sha256": refs["qualification.json"], "readback": "REVIEWED"},
                 "native custody review required")
    check_pe(root/"engine.exe", size, digest)
    files = [{"path": PREFIX+name, "bytes": n, "sha256": sha, "role": ROLES[name]}
             for name, n, sha in (("engine.exe", size, digest),
                 ("admission.json", len(raw), expected_review),
                 ("NOTICES.txt", len(blobs["NOTICES.txt"]), refs["NOTICES.txt"]))]
    files.sort(key=lambda x: x["path"])
    return {"status": "REVIEW_BINDINGS_PASS_NOT_ADMITTED", "source_commit": source,
            "component_name": COMPONENT, "entrypoint": PREFIX+"engine.exe",
            "component": {"version": "R2.1", "origin_sha256": refs["qualification.json"],
                          "license_sha256": refs["rights.json"]},
            "files": files, "inventory_files": [dict(f, component=COMPONENT) for f in files]}


def check_manifest(payload, manifest_raw, expected_manifest, custody_root, expected_review):
    """Future installer preflight: independent outer manifest plus exact local review.
    No route availability or permission is returned. Current C25 assembly refuses
    app/native entirely until separate admission and product lifecycle qualification.
    """
    plan = reviewed_entries(custody_root, expected_review)
    payload = core.safe_dir(payload)
    custody_root = core.safe_dir(custody_root)
    core.require(not payload.is_relative_to(custody_root) and not custody_root.is_relative_to(payload),
                 "native custody/payload overlap")
    manifest = core.parse_manifest(manifest_raw, expected_manifest)
    native = [f for f in manifest["files"] if f["path"].casefold().startswith(PREFIX)]
    core.require(native == plan["files"], "native manifest entries mismatch")
    for f in native:
        path = payload / core.relpath(f["path"])
        core.safe_dir(path.parent)
        core.require(core.file_hash(path) == (f["bytes"], f["sha256"]), "native manifest bytes changed")
    core.verify_payload(payload, manifest)
    return plan

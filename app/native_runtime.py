"""Public experimental AR02D admission; no discovery or fallback."""
import hashlib
import json
import os
from pathlib import Path
import struct
import re

APP = Path(__file__).resolve().parent
FILES = ("engine.exe", "qualification.json", "NOTICES.txt", "build.json")
PIN = "native-product.json"
SCOPE = "PUBLIC_EXPERIMENTAL"
def verify(app=APP, *, windows=True):
    import install_core as core
    core.require(not windows or os.name == "nt", "AR02 requires Windows")
    app = core.safe_dir(app)
    pin = app / PIN
    core.require(core.no_link(pin).st_size <= 65536, "AR02 pin cap")
    raw = pin.read_bytes()
    p = json.loads(raw)
    core.require(type(p) is dict and core.canonical(p) == raw and
        set(p) == {"schema","scope","source_commit","files"} and
        p["schema"] == "BCE-AR02D-EXPERIMENTAL-1" and p["scope"] == SCOPE and
        re.fullmatch(r"[a-f0-9]{40}", p["source_commit"]) is not None and
        set(p["files"]) == set(FILES), "AR02 pin schema")
    root = core.safe_dir(app/"native")
    core.require(set(x.name for x in root.iterdir()) == set(FILES), "AR02 exact inventory")
    for name in FILES:
        item = p["files"][name]
        core.require(type(item) is dict and set(item) == {"bytes","sha256"} and
                     type(item["bytes"]) is int and 0 < item["bytes"] <= 64*1024**2 and
                     core.sha(item["sha256"]) and core.file_hash(root/name) ==
                     (item["bytes"], item["sha256"]), "AR02 native digest mismatch: "+name)
    exe = root/"engine.exe"
    q = json.loads((root/"qualification.json").read_bytes())
    core.require(q["source"] == p["source_commit"] and q["runner_status"] == "success" and
                 q["build"]["sha256"] == p["files"]["engine.exe"]["sha256"] and
                 q["paired"]["status"] == "PAIRED_FIXTURE_PASS_NOT_ADMITTED" and
                 q["paired"]["native"]["semantic"] == q["paired"]["reference"]["semantic"] and
                 q["recovery"]["status"] == "PASS_IN_SCOPE" and q["recovery"]["count"] == 11,
                 "AR02 qualification mismatch")
    with exe.open("rb") as h:
        dos = h.read(64)
        core.require(len(dos)==64 and dos[:2]==b"MZ", "AR02 DOS header")
        offset = struct.unpack_from("<I", dos, 60)[0]
        core.require(64<=offset<=p["files"]["engine.exe"]["bytes"]-26, "AR02 PE offset")
        h.seek(offset); pe=h.read(26)
        core.require(pe[:4]==b"PE\0\0" and pe[4:6]==b"\x64\x86" and pe[24:26]==b"\x0b\x02", "AR02 PE x64")
    core.require(core.file_hash(exe)==(p["files"]["engine.exe"]["bytes"],p["files"]["engine.exe"]["sha256"]), "AR02 binary changed")
    return exe

def available(app=APP):
    try:
        verify(app)
        return True
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError,RuntimeError):
        return False

def require_exe(app=APP):
    try:
        return verify(app)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,ImportError,RuntimeError) as exc:
        raise ValueError("AR02 native exact product admission required") from exc

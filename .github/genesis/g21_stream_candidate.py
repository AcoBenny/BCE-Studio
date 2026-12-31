"""Fresh streaming policy variant only. Keep both historical materializers intact."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import g21_1r_candidate as c
from g21_1r_candidate import require, sha

STREAM = "docs/nexus-x10/genesis/g21_stream_policy.py"
STREAM_SHA = "05030eeb2fd0adcc75fa69f6d333243c914d281568d28b1a071ab644e9b2fb1e"
BOUND_SHA = "0465d6d4af5c30613365ea671ed09613c13a9a45cb7e248c17c76b006e7ed05a"
BINDING = b"from g21_stream_policy import streaming_controller\nController = streaming_controller(Controller)\n"
MARKER = b"if __name__=='__main__':raise SystemExit(main())"


def identity(bundle, source, digest):
    import portable_manifest as pm
    m = pm.verify(bundle)
    require(re.fullmatch("[0-9a-f]{40}",source) and source != c.BASE_SOURCE and source == m["source"]
            and sha(bundle/"manifest.json") == digest and len(m["files"]) == 897
            and m["engine_archive_sha256"] == c.ARCHIVE_SHA and m["model_included"] is False
            and all(m["files"][p]["sha256"] == pin for p,pin in
                    ((c.GATEWAY,BOUND_SHA),(c.POLICY,c.POLICY_SHA),(STREAM,STREAM_SHA))),
            "HOLD_STREAM_MANIFEST")
    return m


def evidence(source, digest):
    return dict(base_source=c.BASE_SOURCE, base_zip_sha256=c.BASE_ZIP_SHA, source=source,
                gateway_sha256=BOUND_SHA, policy_sha256=c.POLICY_SHA, stream_sha256=STREAM_SHA,
                manifest_sha256=digest, files=897, changed_payloads=[c.GATEWAY,c.POLICY,STREAM],
                engine_archive_sha256=c.ARCHIVE_SHA, model_included=False)


def prepare_inventory(args):
    source, out = args.source, Path(args.out).absolute()
    require(re.fullmatch("[0-9a-f]{40}",source) and source != c.BASE_SOURCE,"HOLD_STREAM_SOURCE")

    def pinned(path, digest):
        data = subprocess.check_output(["git","-C",str(args.repo),"show",source+":"+path])
        require(hashlib.sha256(data).hexdigest() == digest,"HOLD_STREAM_PIN")
        return data

    gateway = pinned(c.GATEWAY,c.CANDIDATE_GATEWAY_SHA)
    require(gateway.count(MARKER) == 1,"HOLD_GATEWAY_SHAPE")
    changes = {c.GATEWAY:gateway.replace(MARKER,BINDING+MARKER),
               c.POLICY:pinned(c.POLICY_SOURCE,c.POLICY_SHA),
               STREAM:pinned(".github/genesis/g21_stream_policy.py",STREAM_SHA)}
    require(hashlib.sha256(changes[c.GATEWAY]).hexdigest() == BOUND_SHA,"HOLD_GATEWAY_PIN")
    c.extract_verified(Path(args.base_zip),out)
    sys.dont_write_bytecode = True
    sys.path.insert(0,str(out/"docs/nexus-x10/genesis"))
    import portable_manifest as pm
    base = pm.verify(out)
    expected = dict(base["files"])
    require(base["source"] == c.BASE_SOURCE and base["engine_archive_sha256"] == c.ARCHIVE_SHA
            and len(expected) == 895 and expected[c.GATEWAY]["sha256"] == c.BASE_GATEWAY_SHA
            and set(changes).intersection(expected) == {c.GATEWAY},"HOLD_BASE_MANIFEST")
    for path, data in changes.items():
        with (out/path).open("wb" if path == c.GATEWAY else "xb") as f:
            f.write(data)
        expected[path] = dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
    require(pm.inventory(out) == expected,"HOLD_STREAM_DELTA")
    (out/"manifest.json").unlink()
    manifest = pm.write(out,source,base["python"],c.ARCHIVE_SHA)
    digest = sha(out/"manifest.json")
    require(manifest["files"] == expected and identity(out,source,digest) == manifest,"HOLD_STREAM_VERIFY")
    result = evidence(source,digest)
    path = Path(args.evidence).absolute()
    require(path == out.parent/"candidate-evidence.json","HOLD_STREAM_EVIDENCE")
    with path.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,sort_keys=True,separators=(",",":"))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("repo","source","base-zip","out","evidence"):
        parser.add_argument("--"+name,required=True)
    try:
        require(os.name == "nt","HOLD_WINDOWS_REQUIRED")
        prepare_inventory(parser.parse_args())
    except Exception:
        print("G211R_INTEGRATED=HOLD_MATERIALIZATION",flush=True)
        raise SystemExit(2)

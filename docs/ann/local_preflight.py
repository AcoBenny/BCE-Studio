"""One-command local preflight with create-only evidence export; no backend execution."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import stat
import uuid

import hardware_governor as h
import local_registration as reg
import provider_observer as observer

SCHEMA = "BCE-ANN-LOCAL-PREFLIGHT-1"
CONFIG_SCHEMA = "BCE-ANN-LOCAL-PREFLIGHT-CONFIG-1"
MAX_CONFIG = 32 * 1024
MAX_REPORT = 256 * 1024
DEFAULT_CONFIG = Path.home() / ".bce-ann" / "preflight.json"


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        h.require(key not in result, "duplicate config key")
        result[key] = value
    return result


def _fields(value, required, optional=()):
    h.require(type(value) is dict and set(required) <= value.keys()
              and value.keys() <= set(required) | set(optional), "invalid config fields")


def _path(value):
    h.require(type(value) is str and 0 < len(value) <= 4096 and
              not any(ord(c)<32 for c in value) and Path(value).is_absolute(), "absolute path required")
    return Path(value)


def _route(value):
    h.require(type(value) is str and re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value),
              "invalid route label")
    return value


def load_config(path):
    """Accept owner intent only, not reported measurements, commands or imported evidence."""
    path = Path(path)
    h.require(stat.S_ISREG(path.lstat().st_mode) and not path.is_symlink(),
              "regular local configuration required")
    with path.open("rb") as stream:
        h.require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), "regular configuration required")
        raw = stream.read(MAX_CONFIG + 1)
    h.require(0<len(raw)<=MAX_CONFIG, "config size")
    config = json.loads(raw, object_pairs_hook=_pairs)
    _fields(config, ("schema","models","runtime","workload","selection"), ("policy_dir","pid"))
    h.require(config["schema"]==CONFIG_SCHEMA, "config schema")
    models = config["models"]
    _fields(models, h.ROLES)
    paths, expected = {}, {}
    for role, value in models.items():
        _fields(value, ("path",), ("sha256",))
        paths[role] = _path(value["path"])
        if "sha256" in value:
            h.require(h.digest(value["sha256"]), "model digest")
            expected[role] = value["sha256"]
    runtime = config["runtime"]
    _fields(runtime, ("path","sha256"))
    h.require(h.digest(runtime["sha256"]), "runtime digest")
    work = config["workload"]
    _fields(work, ("id","prompt_tokens","output_tokens"))
    workload = h.Workload(**work)
    h.require(workload.valid(), "workload identity")
    choice = config["selection"]
    _fields(choice, ("mode",), ("role","route","complexity","allowed_routes"))
    if "route" in choice:
        _route(choice["route"])
    if "allowed_routes" in choice:
        h.route_allowlist(choice["allowed_routes"])
        for label in choice["allowed_routes"]:
            _route(label)
    reg.n.select_request(**choice)
    pid = config.get("pid")
    h.require(pid is None or (type(pid) is int and 0 < pid <= 0xffffffff), "invalid existing PID")
    return dict(paths=paths, runtime=_path(runtime["path"]), runtime_sha256=runtime["sha256"],
                workload=workload, expected_models=expected, pid=pid,
                policy_dir=_path(config["policy_dir"]) if "policy_dir" in config else None, **choice)


def preflight(config_path):
    try:
        args = load_config(config_path)
        snapshot = reg.register(**args)
        body = dict(schema=SCHEMA, status=snapshot["status"], registration=snapshot,
                    observer=observer.requirements(snapshot))
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, RecursionError):
        # No private input path, exception text, PID or raw configuration in export.
        body = dict(schema=SCHEMA,status="HOLD_PREFLIGHT_CONFIG_OR_INSPECTION",
                    registration=None, observer=None)
    body.update(authority=False, reservation="NOT_CREATED", real_dispatches=0,
                neural_inference="NOT_RUN", created_utc=datetime.now(timezone.utc).isoformat())
    return dict(report=body, sha256=h.identity(body))


def export_report(envelope, folder):
    """New file only, bounded complete envelope with digest; no network or overwrite."""
    folder = Path(folder)
    h.require(folder.is_dir() and not folder.is_symlink()
              and not getattr(folder,"is_junction",lambda:False)(), "existing local report directory required")
    h.require(envelope["sha256"]==h.identity(envelope["report"]), "report digest")
    data = (json.dumps(envelope, sort_keys=True, ensure_ascii=True, allow_nan=False, indent=2)+"\n").encode()
    h.require(len(data)<=MAX_REPORT, "report size")
    path = folder / ("bce-ann-preflight-"+uuid.uuid4().hex+".json")
    # Exclusive publication: never replace an existing file. Interrupted exports
    # are not valid evidence unless the complete envelope and digest are readable.
    fd = os.open(path, os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_BINARY",0),0o600)
    with os.fdopen(fd,"wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    return path


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    p.add_argument("--report-dir", type=Path, help="existing private directory; defaults to config parent")
    a = p.parse_args(argv)
    if sys.version_info < (3,12):
        print("HOLD: Python 3.12+ required; no installation attempted.")
        return 2
    try:
        envelope = preflight(a.config)
        path = export_report(envelope, a.report_dir or a.config.parent)
        print(envelope["report"]["status"]+" | Report: "+str(path))
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        print("HOLD_REPORT_EXPORT: no usable report exported.")
    return 2  # A completed report does not mean real admission.


if __name__ == "__main__":
    raise SystemExit(main())

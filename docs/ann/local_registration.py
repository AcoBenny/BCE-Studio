"""Owner-local GGUF registration/preflight. Never loads a backend or reserves resources."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path

import backend_bridge as bridge
import hardware_discovery as hd
import hardware_governor as h
import navigator as n
import pilot_qualification as pilot
import policy_memory as pm

SCHEMA = "BCE-ANN-LOCAL-REGISTRATION-1"
ERRORS = (OSError, ValueError, TypeError, KeyError, RuntimeError)


def _path(value):
    # Do not resolve symlinks before the existing regular-file source guard.
    return Path(os.path.abspath(os.fspath(value)))


def _host(hosts, folder):
    if folder not in hosts:
        try:
            hosts[folder] = hd.discover(folder)
        except ERRORS:
            hosts[folder] = {}
    return hosts[folder]


def register(paths, runtime, runtime_sha256, workload, *, mode, role=None, route=None,
             complexity=None, allowed_routes=None, expected_models=None, policy_dir=None, pid=None):
    """One bounded in-memory roster; report is a snapshot, never a reusable permit."""
    selected = n.select_request(mode, role=role, route=route, complexity=complexity,
                                allowed_routes=allowed_routes)
    h.require(set(paths) == set(h.ROLES) and isinstance(workload, h.Workload) and workload.valid(),
              "explicit three-role roster and workload required")
    h.require(h.digest(runtime_sha256), "explicit expected runtime SHA256 required")
    h.require(pid is None or (type(pid) is int and 0 < pid <= 0xffffffff), "invalid existing PID")
    expected = {} if expected_models is None else dict(expected_models)
    h.require(set(expected) <= set(h.ROLES) and all(h.digest(v) for v in expected.values()),
              "invalid expected model digest")
    paths = {r: _path(paths[r]) for r in h.ROLES}
    hosts, held, models, rows = {}, {}, {}, {}
    with ExitStack() as stack:
        runtime_file = None
        try:
            runtime_file = stack.enter_context(bridge.HeldFile(runtime, runtime_max_bytes=bridge.gg.MAX_FILE))
            runtime_info = pilot.artifact_probe(runtime_file, runtime_sha256)
        except ERRORS:
            runtime_info = dict(status="HOLD_RUNTIME_METADATA", authority=False)
        store_dir = _path(policy_dir) if policy_dir is not None else None
        store = _host(hosts, store_dir) if (store_dir is not None and store_dir.is_dir()
                and not store_dir.is_symlink() and not getattr(store_dir, "is_junction", lambda: False)()) else {}
        for r, path in paths.items():
            try:
                if path not in held:
                    held[path] = stack.enter_context(bridge.HeldFile(path, model=True))
                source = held[path]
                model = h.Model.from_map(source.model_map)
                h.require(r not in expected or expected[r] == model.source_sha256, "HOLD_MODEL_IDENTITY")
                models[r] = model
                host = _host(hosts, path.parent)
                rows[r] = dict(status="MODEL_IDENTIFIED", model_sha256=model.source_sha256,
                               map_sha256=model.map_sha256, file_bytes=model.file_bytes,
                               architecture=source.model_map["architecture"],
                               hardware_sha256=host.get("hardware_sha256"),
                               model_volume_sha256=host.get("volume_sha256"),
                               model_medium=host.get("storage", {}).get("medium", "UNKNOWN"),
                               os_ram=host.get("ram"), expected_digest_matched=r in expected)
            except ERRORS:
                rows[r] = dict(status="HOLD_MODEL_IDENTITY")
        # Optional owner-selected running process, never an attach/load/launch.
        # Probe after registration hashing so the witness is as recent as possible.
        if pid is not None and runtime_info["status"] == "NATIVE_HEADER_MATCH":
            try:
                runtime_info["process"] = pilot.process_witness(pid, runtime_file)
            except (OSError, ValueError, TypeError, IndexError, AttributeError):
                runtime_info["process"] = dict(status="HOLD_PROCESS_WITNESS", authority=False)
        # No authorization survives this invocation. Recheck all held sources after
        # hashing/discovery, including shared paths across different role slots.
        for r in tuple(models):
            try:
                held[paths[r]].check()
            except ERRORS:
                del models[r]
                rows[r] = dict(status="HOLD_SOURCE_CHANGED")
        if runtime_file is not None:
            try:
                runtime_file.check()
            except ERRORS:
                runtime_info = dict(status="HOLD_RUNTIME_CHANGED", authority=False)
        host_ids = {row.get("hardware_sha256") for row in rows.values()
                    if row["status"] == "MODEL_IDENTIFIED"}
        coherent = len(host_ids) == 1 and all(h.digest(x) for x in host_ids)
        runtime_ok = runtime_info["status"] == "NATIVE_HEADER_MATCH"
        for r, row in rows.items():
            row.update(availability="NOT_QUALIFIED", runtime_sha256=runtime_info.get("runtime_sha256"),
                       policy_status="HOLD_STORE_SCOPE")
            if r not in models or not coherent or not runtime_ok:
                row["policy_status"] = "HOLD_IDENTITY"
                continue
            # Existing PolicyMemory uses one verified SSD volume for route and store.
            # Do not alias observations across volumes or write a fake observation.
            if (store.get("storage", {}).get("medium") != "SSD"
                    or store.get("hardware_sha256") != row["hardware_sha256"]
                    or not h.digest(store.get("volume_sha256"))
                    or store["volume_sha256"] != row["model_volume_sha256"]):
                continue
            fields = dict(model_sha256=row["model_sha256"], map_sha256=row["map_sha256"],
                          runtime_sha256=runtime_sha256, hardware_sha256=row["hardware_sha256"],
                          volume_sha256=store["volume_sha256"], workload_id=workload.id, role=r,
                          prompt_tokens=workload.prompt_tokens, output_tokens=workload.output_tokens)
            row["prospective_policy_scope_sha256"] = h.identity(pm.scope_binding(fields, "MEASURED"))
            row["policy_status"] = "HOLD_NO_AUTHENTICATED_CANDIDATE"
        # Empty real route roster by construction. Governor can preview only when
        # its complete exact identity prerequisites are met; never reserve.
        governor_status = "NOT_RUN_INCOMPLETE_IDENTITY"
        if len(models) == len(h.ROLES) and coherent and runtime_ok:
            gov = h.Governor(models, (), next(iter(host_ids)))
            preview = gov.preview(complexity=next(k for k, v in h.COMPLEXITY.items() if v == selected),
                                  workload=workload,
                                  allowed_routes=[route] if mode == "manual" else allowed_routes)
            governor_status = preview["status"]
        if selected not in models:
            status = "HOLD_SELECTED_MODEL"
        elif not runtime_ok:
            status = "HOLD_RUNTIME"
        elif not coherent or not h.digest(rows[selected]["hardware_sha256"]):
            status = "HOLD_HARDWARE_IDENTITY"
        else:
            status = "HOLD_REAL_PROVIDER_NOT_QUALIFIED"
        return dict(schema=SCHEMA, status=status, origin="LOCAL_METADATA_ONLY",
                    selected_role=selected, mode=mode.upper(), roles=rows, runtime=runtime_info,
                    selection=dict(role=role, route=route, complexity=complexity,
                                   allowed_routes=list(allowed_routes) if allowed_routes is not None else None),
                    workload=dict(workload_id=workload.id, prompt_tokens=workload.prompt_tokens,
                                  output_tokens=workload.output_tokens),
                    selected_host=hosts.get(paths[selected].parent, {}) if selected in models else {},
                    governor=governor_status, provider_protocol="HOLD_NO_LIVE_OBSERVER",
                    engine_budget="HOLD_NO_AUTHENTICATED_ENGINE_BUDGET",
                    lifecycle="HOLD_NO_AUTHENTICATED_RESIDENCY_PROOF", reservation="NOT_CREATED",
                    policy_reads=0, policy_writes=0, registry_writes=0, real_dispatches=0,
                    neural_inference="NOT_RUN", authority=False)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for role in h.ROLES:
        p.add_argument("--"+role.lower(), required=True, type=Path)
        p.add_argument("--"+role.lower()+"-sha256")
    p.add_argument("--runtime", required=True, type=Path)
    p.add_argument("--runtime-sha256", required=True)
    p.add_argument("--policy-dir", type=Path)
    p.add_argument("--pid", type=int, help="optional PID of an already running selected runtime")
    p.add_argument("--workload-id", required=True, help="SHA256 profile identity, not a raw prompt")
    p.add_argument("--prompt-tokens", required=True, type=int)
    p.add_argument("--output-tokens", required=True, type=int)
    p.add_argument("--mode", required=True, choices=("auto", "manual", "hybrid"))
    p.add_argument("--role", choices=h.ROLES)
    p.add_argument("--route")
    p.add_argument("--complexity", choices=h.COMPLEXITY)
    p.add_argument("--allow-route", action="append")
    args = p.parse_args(argv)
    try:
        report = register({r: getattr(args, r.lower()) for r in h.ROLES}, args.runtime,
                          args.runtime_sha256, h.Workload(args.workload_id, args.prompt_tokens, args.output_tokens),
                          mode=args.mode, role=args.role, route=args.route, complexity=args.complexity,
                          allowed_routes=args.allow_route, policy_dir=args.policy_dir, pid=args.pid,
                          expected_models={r: getattr(args, r.lower()+"_sha256") for r in h.ROLES
                                           if getattr(args, r.lower()+"_sha256") is not None})
    except ERRORS:
        p.error("invalid registration request")
    print(json.dumps(report, sort_keys=True, indent=2))
    return 2  # HOLD is never a successful real admission.


if __name__ == "__main__":
    raise SystemExit(main())

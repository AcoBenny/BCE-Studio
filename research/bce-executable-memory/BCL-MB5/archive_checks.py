"""Round-trip histories and reject malformed archives in disposable directories."""

import json
import shutil
import time
import zipfile

from common import Lab, canonical, fresh_readback, identity, millis, require, write_json
from history_pack import INDEX, exports, history, query_snapshots, scan, unpack


def fail(checks, name, action, destination, *, detail=None):
    try:
        action()
    except (ValueError, OSError, zipfile.BadZipFile) as err:
        checks.check(name, not destination.exists() and (detail is None or detail in str(err)),
                     evidence={"reason": str(err), "no_destination": not destination.exists()})
    else:
        checks.check(name, False)


def change_archive(source, target, *, edit_index=None, edit_member=None, drop=None, duplicate=False):
    with zipfile.ZipFile(source) as incoming, zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as outgoing:
        for name in incoming.namelist():
            if name == drop:
                continue
            data = incoming.read(name)
            if name == INDEX and edit_index:
                data = canonical(edit_index(json.loads(data)))
            if name == edit_member:
                data = bytes([data[0] ^ 1]) + data[1:]
            outgoing.writestr(name, data)
        if duplicate:
            outgoing.writestr("INDEX.JSON", incoming.read(INDEX))


def archive_controls(exe, scratch, paths, lifecycle_goals, checks, deadline):
    results = {}
    started = time.monotonic()
    for arm, source in paths.items():
        require(time.monotonic() < deadline, "Total MB5 wall budget")
        output = scratch / arm
        output.mkdir()
        original = scan(source)
        before, _ = history(source, original)
        goals = lifecycle_goals if arm == "rule_macro" else {before: ["reach", "mb5_seed_a", "mb5_seed_c"]}
        baseline, query_ms = query_snapshots(source, exe, goals)
        plain, packed = output / "plain.zip", output / "pack.zip"
        report = exports(source, plain, packed)
        report["source_query_ms"] = query_ms
        for kind, file in (("plain", plain), ("packed", packed)):
            destination = output / f"restored-{kind}"
            restored = unpack(file, destination, exe, packed=kind == "packed")
            checks.check(f"{arm} {kind} byte-identical complete retained history", restored["inventory"] == original)
            answers, duration = query_snapshots(destination, exe, goals)
            checks.check(f"{arm} {kind} replay of current and historical proof receipts", answers == baseline)
            with Lab(destination, exe) as lab:
                state = identity(lab)
            sample = fresh_readback(exe, destination, goals[before])
            checks.check(f"{arm} {kind} native fresh-process readback", sample["identity"] == state
                         and sample["matches"] == baseline[before]["matches"])
            report[f"{kind}_restore_and_check_ms"] = restored["unpack_and_verify_ms"]
            report[f"{kind}_restored_query_ms"] = duration
        checks.check(f"{arm} source unchanged", scan(source) == original)
        report["pack_vs_raw_savings_fraction"] = 1 - report["pack_bytes"] / report["source_logical_bytes"]
        report["pack_vs_zip_savings_fraction"] = 1 - report["pack_bytes"] / report["plain_zip_bytes"]
        report["peak_observed_coexisting_file_bytes"] = (3 * report["source_logical_bytes"]
                                                          + report["pack_bytes"] + report["plain_zip_bytes"])
        report["sampled_native_proof_revisions"] = len(goals)
        results[arm] = report
    experiment = scratch / "negative"
    experiment.mkdir()
    source = paths["unlearned"]
    original = scan(source)
    sample_archive = scratch / "unlearned/pack.zip"
    with zipfile.ZipFile(sample_archive) as z:
        members = [name for name in z.namelist() if name != INDEX]
    target = experiment / "unpublished"
    variants = [
        ("missing object", {"drop": members[0]}, "Missing or extra"),
        ("corrupt object with valid ZIP CRC", {"edit_member": members[0]}, "SHA-256"),
        ("duplicate archive identity", {"duplicate": True}, "Duplicate"),
        ("traversal in materialized names", {"edit_index": lambda body: {
            **body, "entries": {**body["entries"], "../escape": next(iter(body["entries"].values()))}}}, "path denied"),
        ("wrong object hash in canonical index", {"edit_index": lambda body: {
            **body, "entries": {**body["entries"], "CURRENT": {**body["entries"]["CURRENT"], "sha256": "f" * 64}}}},
         "Missing or extra"),
    ]
    for index, (name, change, reason) in enumerate(variants, 1):
        broken = experiment / f"variant-{index}.zip"
        change_archive(sample_archive, broken, **change)
        fail(checks, name, lambda: unpack(broken, target, exe, packed=True), target, detail=reason)
    truncated = experiment / "truncated.zip"
    truncated.write_bytes(sample_archive.read_bytes()[:-40])
    fail(checks, "truncated ZIP", lambda: unpack(truncated, target, exe, packed=True), target)
    fail(checks, "bounded decompressed output", lambda: unpack(sample_archive, target, exe, packed=True, limit=1024),
         target, detail="decompression cap")

    def interrupt():
        raise OSError("injected interrupt before publication")

    fail(checks, "interrupted restore", lambda: unpack(sample_archive, target, exe, packed=True, fault=interrupt),
         target, detail="injected interrupt")
    fail(checks, "interrupted export package", lambda: exports(source, experiment / "no-plain.zip", target,
                                                                 fault=interrupt), target, detail="injected interrupt")
    checks.check("interrupted export published neither path", not (experiment / "no-plain.zip").exists())
    drift = experiment / "drift"
    shutil.copytree(source, drift)

    def advance_pointer():
        (drift / "CURRENT").write_bytes(b"f" * 64 + b"\n")

    fail(checks, "source pointer drift during packing", lambda: exports(drift, experiment / "drift-plain.zip", target,
                                                                        fault=advance_pointer),
         target, detail="source changed")
    fail(checks, "stale source pointer refused before export", lambda: exports(drift, experiment / "stale-plain.zip", target),
         target, detail="Stale pointer")
    checks.check("negative controls never changed original history", scan(source) == original)
    checks.check("three differently sized complete histories", len({row["source_logical_bytes"] for row in results.values()}) == 3)
    write_json(scratch / "archive-receipts.local.json", results)
    return {"status": "PASS", "full_revision_export_only": True, "histories": results,
            "wall_ms": millis(started), "compression_target_vs_raw": 0.25,
            "target_observed": all(row["pack_vs_raw_savings_fraction"] >= 0.25 for row in results.values()),
            "smaller_than_plain_zip": all(row["pack_vs_zip_savings_fraction"] > 0 for row in results.values())}

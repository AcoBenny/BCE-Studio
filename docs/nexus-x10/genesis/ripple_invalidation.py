"""G07: atomic bounded Ripple for declared G04 local source mutations only.

No FCR mutation, dependency discovery, external mutation acknowledgement, cache,
or admission. Completeness is relative to the committed G04 edges, not FCR truth.
Pinned to G04 Registry v1's transaction and private custody primitives.
"""
from collections import deque

import bounded_registry as g04
import exact_cell as cell

SCOPE = "G04_LOCAL_DECLARED"
MAX_CHANGES = 16
MAX_FANOUT = 128
MAX_STREAM = 512
MAX_NODES = 512


def apply_delta(registry, *, source_scope, expected_snapshot, changes,
                fanout=MAX_FANOUT, stream=MAX_STREAM, nodes=MAX_NODES):
    """Atomic planned local SOURCE change plus reverse closure and negative epochs.

    Each change has kind, key, expected_revision (None only for never-seen
    source), observation (None retires). Caller must own the complete local
    mutation; do NOT call after an external authoritative mutation. On refused
    budget or stale input the *local* mutation has not happened. Reattest
    negatives in a separate transaction following any VALUE change.
    """
    g04.require(type(registry) is g04.Registry, "G04_REGISTRY_REQUIRED")
    g04.require(type(source_scope) is str and source_scope == SCOPE,
                "HOLD_UNPROVEN_SOURCE_COMPLETENESS")
    g04.sha(expected_snapshot)
    for n, cap in ((fanout, MAX_FANOUT), (stream, MAX_STREAM), (nodes, MAX_NODES)):
        g04.require(type(n) is int and 1 <= n <= cap, "RIPPLE_LIMIT")
    g04.require(type(changes) is list and 1 <= len(changes) <= MAX_CHANGES,
                "CHANGE_LIMIT")
    # Detach and bound all caller data before taking any transactional action.
    changes = cell.load_canonical(cell.canonical_bytes(changes))
    seen = set()
    for change in changes:
        g04.require(type(change) is dict and change.keys() ==
                    {"kind", "key", "expected_revision", "observation"}, "CHANGE_FIELDS")
        key = (g04.kind(change["kind"]), g04.sha(change["key"]))
        g04.require(key not in seen, "DUPLICATE_CHANGE")
        seen.add(key)
        for field in ("expected_revision", "observation"):
            if change[field] is not None:
                g04.sha(change[field])
    changes.sort(key=lambda c: (c["kind"], c["key"]))
    r = registry
    with r._txn():
        g04.require(r._meta()["snapshot"] == expected_snapshot, "STALE_SNAPSHOT")
        pending = []
        revisions = []
        for c in changes:
            k, key = c["kind"], c["key"]
            old = r._fact(k, key)
            g04.require(old is None or old["origin"] == "SOURCE", "SOURCE_CELL_COLLISION")
            g04.require((old["revision"] if old is not None else None) ==
                        c["expected_revision"], "STALE_SOURCE_REVISION")
            active = c["observation"] is not None
            g04.require(active or old is not None, "UNKNOWN_SOURCE")
            obs = c["observation"] if active else old["observation"]
            if old is not None and old["active"] == int(active) and old["observation"] == obs:
                revisions.append((k, key, old["revision"]))
            else:
                pending.append((k, key, active, obs))
        value_change = any(k == "VALUE" for k, _, _, _ in pending)
        g04.require(not value_change or all(c["kind"] == "VALUE" for c in changes),
                    "NEGATIVE_REATTEST_SEPARATELY")
        roots = {(k, key) for k, key, _, _ in pending}
        negatives = []
        scanned = 0

        def charge():
            nonlocal scanned
            scanned += 1
            g04.require(scanned <= stream, "RIPPLE_STREAM_CAP")

        if value_change:
            # G04 conservative completeness: any inserted/changed/retired
            # VALUE can falsify every active SOURCE absence/range observation.
            for f in r._db.execute("SELECT kind,key FROM facts WHERE origin='SOURCE' "
                                   "AND active=1 AND kind IN ('ABSENCE','RANGE') ORDER BY kind,key "
                                   "LIMIT ?", (stream+1,)):
                charge()
                k, key = f["kind"], f["key"]
                fact = r._fact(k, key)
                g04.require(fact is not None and fact["origin"] == "SOURCE" and
                            fact["active"], "NEGATIVE_INTEGRITY")
                roots.add((k, key))
                g04.require(len(roots) <= nodes, "RIPPLE_NODE_CAP")
                negatives.append((k, key, fact["observation"]))
        g04.require(len(roots) <= nodes, "RIPPLE_NODE_CAP")
        scheduled = set(roots)
        todo = deque(sorted(roots))
        targets = set()
        # Stable transaction snapshot, bounded queue, per-root bounded cursor.
        # Charge even duplicate edge visits; deduplicate nodes, not work.
        while todo:
            k, key = todo.popleft()
            root = r._fact(k, key)
            for i, edge in enumerate(r._db.execute(
                "SELECT subject,revision FROM edges WHERE kind=? AND key=? ORDER BY subject LIMIT ?",
                (k, key, fanout+1)), 1):
                charge()
                g04.require(i <= fanout, "RIPPLE_FANOUT_CAP")
                g04.require(root is not None and root["active"] and
                            edge["revision"] == root["revision"], "EDGE_REVISION_INTEGRITY")
                subject = edge["subject"]
                target = r._fact("VALUE", subject)
                g04.require(target is not None and target["origin"] == "CELL" and
                            target["active"], "EDGE_TARGET_INTEGRITY")
                node = ("VALUE", subject)
                targets.add(subject)
                if node not in scheduled:
                    g04.require(len(scheduled) < nodes, "RIPPLE_NODE_CAP")
                    scheduled.add(node)
                    todo.append(node)
        # G04 rejects cycles on publication and audits on reopen; the
        # visited set also guarantees bounded closure on repeated paths.
        # No writes until the entire bounded plan has been formed.
        r._drop(targets)
        for k, key, active, obs in pending:
            revisions.append((k, key, r._write_fact(k, key, "SOURCE", active, obs)))
        retired = []
        for k, key, obs in negatives:
            retired.append((k, key, r._write_fact(k, key, "SOURCE", False, obs)))
        # G04 _txn also verifies record/byte/page/file budgets before COMMIT.
        receipt = {"status": "APPLIED_LOCAL", "scope": SCOPE,
                   "snapshot": expected_snapshot, "source_revisions": sorted(revisions),
                   "retired_negatives": retired, "invalidated": sorted(targets),
                   "nodes": len(scheduled), "stream_rows": scanned}
    return receipt

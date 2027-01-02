"""Read-only projection of an independently supplied Codex app-server JSONL stream.

Experimental diagnostic only. Never starts a server/session, reads saved chat logs,
controls RCA/AEGIS, authenticates provenance, or manufactures admission receipts.
No prompts, responses, tool arguments, reasoning text or raw identifiers are emitted.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

METHODS = {
    "thread/started": "ThreadStartedNotification",
    "turn/started": "TurnStartedNotification",
    "thread/tokenUsage/updated": "ThreadTokenUsageUpdatedNotification",
    "item/started": "ItemStartedNotification",
    "item/completed": "ItemCompletedNotification",
    "model/rerouted": "ModelReroutedNotification",
    "turn/completed": "TurnCompletedNotification",
}
ACTION_TYPES = frozenset({
    "commandExecution", "fileChange", "mcpToolCall", "dynamicToolCall",
    "collabAgentToolCall", "subAgentActivity", "webSearch", "imageView",
    "imageGeneration", "sleep",
})
TOKEN_FIELDS = ("inputTokens", "outputTokens", "cachedInputTokens",
                "reasoningOutputTokens", "totalTokens")
MAX_LINE_BYTES = 4 * 1024 * 1024
MAX_LINES = 20000


class InvalidTrace(ValueError):
    """Fixed diagnostic codes only; never include source contents."""


def need(ok, code):
    if not ok:
        raise InvalidTrace(code)


def obj(x):
    need(isinstance(x, dict), "INVALID_OBJECT")
    return x


def ident(x):
    need(isinstance(x, str) and 0 < len(x) <= 1024, "INVALID_IDENTIFIER")
    return x


def digest(x):
    return hashlib.sha256(ident(x).encode("utf-8")).hexdigest()


def count(x):
    need(type(x) is int and x >= 0, "INVALID_COUNTER")
    return x


def loads(raw):
    def pairs(xs):
        out = {}
        for k, v in xs:
            need(k not in out, "DUPLICATE_JSON_KEY")
            out[k] = v
        return out
    def invalid_constant(_):
        raise InvalidTrace("INVALID_JSON_CONSTANT")
    try:
        return obj(json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid_constant))
    except (UnicodeError, RecursionError, json.JSONDecodeError):
        raise InvalidTrace("INVALID_JSON") from None


def audit_schema(root):
    """Validate the event fields against the generated, installed protocol schema."""
    root = Path(root)
    files = {}
    manifest = json.loads((root / "ServerNotification.json").read_bytes())
    methods = {
        m for entry in manifest["oneOf"]
        for m in entry.get("properties", {}).get("method", {}).get("enum", [])
    }
    need(set(METHODS) <= methods, "METHOD_SCHEMA_DRIFT")
    shapes = {}
    for method, name in METHODS.items():
        p = root / "v2" / (name + ".json")
        raw = p.read_bytes()
        files["v2/" + p.name] = hashlib.sha256(raw).hexdigest()
        shapes[method] = json.loads(raw)
    files["ServerNotification.json"] = hashlib.sha256(
        (root / "ServerNotification.json").read_bytes()).hexdigest()

    def fields(schema, keys):
        need(set(keys) <= set(schema.get("properties", {})), "FIELD_SCHEMA_DRIFT")
    th = shapes["thread/started"]
    fields(th, ["thread"])
    fields(th["definitions"]["Thread"], ["id", "sessionId", "ephemeral", "model",
                                            "modelProvider", "forkedFromId", "parentThreadId"])
    for method in ("turn/started", "turn/completed"):
        schema = shapes[method]
        fields(schema, ["threadId", "turn"])
        fields(schema["definitions"]["Turn"], ["id", "status", "durationMs"])
    usage = shapes["thread/tokenUsage/updated"]
    fields(usage, ["threadId", "turnId", "tokenUsage"])
    fields(usage["definitions"]["ThreadTokenUsage"], ["last", "total"])
    fields(usage["definitions"]["TokenUsageBreakdown"], TOKEN_FIELDS)
    for method in ("item/started", "item/completed"):
        schema = shapes[method]
        fields(schema, ["threadId", "turnId", "item"])
        variants = {
            v["properties"]["type"]["enum"][0]: v
            for v in schema["definitions"]["ThreadItem"]["oneOf"]
        }
        need(ACTION_TYPES <= variants.keys(), "ITEM_SCHEMA_DRIFT")
        for t in ACTION_TYPES:
            fields(variants[t], ["type", "id"])
    fields(shapes["model/rerouted"], ["threadId", "turnId", "fromModel", "toModel"])
    return {
        "decision": "SCHEMA_COMPATIBLE", "method_count": len(METHODS),
        "schema_sha256": files, "live_transport": "NOT_RUN",
        "model_sessions": 0, "p03_execution_authorized": False,
    }


def observe(lines):
    """Single fresh-thread/single-turn projection. Not a complete trace validator."""
    thread = turn = status = duration = usage = None
    metadata = None
    started, completed = {}, {}
    reroutes = 0
    relevant = ignored = 0
    for i, raw in enumerate(lines, 1):
        need(i <= MAX_LINES and len(raw) <= MAX_LINE_BYTES, "TRACE_LIMIT")
        if not raw.strip():
            continue
        ev = loads(raw)
        need(ev.get("error") is None, "REPORTED_RPC_ERROR")
        method = ev.get("method")
        if not isinstance(method, str) or method not in METHODS:
            ignored += 1
            continue
        relevant += 1
        p = obj(ev.get("params"))
        if method == "thread/started":
            need(thread is None, "MULTIPLE_THREADS")
            t = obj(p.get("thread"))
            thread = ident(t.get("id"))
            need(type(t.get("ephemeral")) is bool, "INVALID_EPHEMERAL")
            model = t.get("model")
            metadata = {
                "thread_sha256": digest(thread),
                "session_sha256": digest(t.get("sessionId")),
                "ephemeral": t["ephemeral"],
                "configured_model_sha256": None if model is None else digest(model),
                "provider_sha256": digest(t.get("modelProvider")),
                "fork_link_reported": t.get("forkedFromId") is not None,
                "parent_link_reported": t.get("parentThreadId") is not None,
            }
            continue
        need(thread is not None and p.get("threadId") == thread, "THREAD_SCOPE_MISMATCH")
        if method == "turn/started":
            need(turn is None, "MULTIPLE_TURNS")
            t = obj(p.get("turn"))
            turn = ident(t.get("id"))
            continue
        if method == "turn/completed":
            t = obj(p.get("turn"))
            need(turn is not None and t.get("id") == turn and status is None,
                 "TURN_SCOPE_OR_DUPLICATE_COMPLETION")
            status = t.get("status")
            need(status in ("completed", "interrupted", "failed"), "INVALID_TURN_STATUS")
            duration = None if t.get("durationMs") is None else count(t["durationMs"])
            continue
        need(turn is not None and p.get("turnId") == turn and status is None,
             "TURN_SCOPE_OR_LATE_EVENT")
        if method == "thread/tokenUsage/updated":
            latest = obj(obj(p.get("tokenUsage")).get("total"))
            candidate = {k: count(latest.get(k)) for k in TOKEN_FIELDS}
            need(usage is None or all(candidate[k] >= usage[k] for k in TOKEN_FIELDS),
                 "COUNTER_DECREASE")
            usage = candidate
        elif method in ("item/started", "item/completed"):
            item = obj(p.get("item"))
            kind = item.get("type")
            if not isinstance(kind, str) or kind not in ACTION_TYPES:
                continue  # never examine reasoning/message contents or tool arguments
            item_id = ident(item.get("id"))
            if method == "item/started":
                need(item_id not in started, "DUPLICATE_ACTION_START")
                started[item_id] = kind
            else:
                need(started.get(item_id) == kind and item_id not in completed,
                     "UNMATCHED_ACTION_COMPLETION")
                completed[item_id] = kind
        elif method == "model/rerouted":
            ident(p.get("fromModel"))
            ident(p.get("toModel"))
            reroutes += 1
    complete_projection = (status == "completed" and duration is not None
                           and usage is not None and started.keys() == completed.keys())
    return {
        "decision": "PARTIAL_DIAGNOSTIC" if complete_projection else "HOLD_INCOMPLETE",
        "input_provenance": "UNAUTHENTICATED_EVENT_STREAM",
        "thread": metadata, "turn_sha256": digest(turn) if turn else None,
        "turn_status": status, "reported_turn_duration_ms": duration,
        "reported_thread_total_tokens": usage,
        "observed_action_like_start_items": len(started) if turn else None,
        "observed_action_like_completed_items": len(completed) if turn else None,
        "unmatched_action_like_starts": len(started.keys() - completed.keys()) if turn else None,
        "observed_model_reroute_notifications": reroutes if turn else None,
        "relevant_notification_count": relevant, "ignored_line_count": ignored,
        "exact_model_build": "UNKNOWN",
        "memory_isolation": "NOT_VERIFIED",
        "rca_host_intervention": "NOT_VERIFIED",
        "aegis_ai_psychiatry_control": "NOT_VERIFIED",
        "hard_resource_caps": "NOT_VERIFIED",
        "full_host_action_count": "UNKNOWN",
        "p03_execution_authorized": False,
    }


def bounded_stdin():
    while True:
        line = sys.stdin.buffer.readline(MAX_LINE_BYTES + 1)
        if not line:
            return
        yield line


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema-dir", help="Audit installed generated app-server schema; no server launch")
    args = parser.parse_args()
    try:
        result = audit_schema(args.schema_dir) if args.schema_dir else observe(bounded_stdin())
        print(json.dumps(result, indent=2, sort_keys=True))
    except (InvalidTrace, OSError, UnicodeError, KeyError, TypeError, json.JSONDecodeError):
        print(json.dumps({"decision": "HOLD_INVALID_INPUT", "p03_execution_authorized": False}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""AR11.2 source-only, owner-supervised C17 bridge; no listener or fallback."""
import argparse
import http.client
import json
import queue
import re
import subprocess
import sys
import time

SCHEMA = "BCE-AR11-CLI-1"
SCOPE = "SOURCE_ONLY_HOLD_REFERENCE"
BODY_MAX = 16384
RESPONSE_MAX = 1048576
DIGEST = re.compile(r"[0-9a-f]{64}")
TOKEN = re.compile(rb'name="bce-session" content="([A-Za-z0-9_-]{43})"')


class Hold(ValueError):
    """Fixed public reason only."""


def need(condition, reason):
    if not condition:
        raise Hold(reason)


def strict(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            need(k not in result, "DUPLICATE_KEY")
            result[k] = v
        return result

    def constant(_):
        raise Hold("NONFINITE_JSON")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)


def generation_body(raw):
    need(0 < len(raw) <= BODY_MAX, "INPUT_SIZE")
    value = strict(raw)
    need(type(value) is dict and set(value) == {"prompt", "limit"}, "INPUT_FIELDS")
    need(type(value["prompt"]) is str and 1 <= len(value["prompt"]) <= 4096, "PROMPT_SIZE")
    need(type(value["limit"]) is int and 1 <= value["limit"] <= 512, "TOKEN_LIMIT")
    body = json.dumps({**value, "persist": False}, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    need(len(body) <= BODY_MAX, "WIRE_SIZE")
    return body


def identity(state, owner):
    need(type(state) is dict and state.get("mode") == "c17"
         and state.get("engine") == "C17 CPU" and state.get("scope") == SCOPE
         and state.get("status") == "LOADED_EXPERIMENTAL"
         and "truth" in state and state["truth"] is None
         and state.get("profile") == owner["profile"]
         and type(state.get("budget_mib")) is int
         and state["budget_mib"] == owner["budget_mib"]
         and state.get("brain_sha256") == owner["brain_sha"]
         and state.get("operations") == ["run", "validate"], "STATE_MISMATCH")
    receipt = state.get("second_brain")
    need(type(receipt) is dict and receipt.get("status") == "LAST_AUTHENTICATED_LOAD_NOT_LIVE_LEASE"
         and receipt.get("source_sha256") == owner["source_sha"]
         and receipt.get("plan_id") == owner["plan_id"], "RECEIPT_MISMATCH")
    profile, brain = receipt.get("profile"), receipt.get("brain")
    need(type(profile) is dict and type(brain) is dict, "REFERENCE_MISSING")
    for ref, namespace, revision, kind in (
            (profile, "c17-profile", owner["profile_digest"], "profile-config"),
            (brain, "brain-container", owner["brain_sha"], "authenticated-load-receipt")):
        provenance = ref.get("provenance")
        need(ref.get("schema") == "BCE-SECOND-BRAIN-REF-1"
             and ref.get("namespace") == namespace and ref.get("revision") == revision
             and ref.get("authority") == "REFERENCE_ONLY"
             and type(ref.get("owner_id")) is str and DIGEST.fullmatch(ref["owner_id"])
             and type(provenance) is dict and provenance.get("kind") == kind
             and type(provenance.get("sha256")) is str and DIGEST.fullmatch(provenance["sha256"]),
             "REFERENCE_MISMATCH")
    import second_brain
    need(profile["owner_id"] == brain["owner_id"]
         and profile["provenance"]["sha256"] == owner["profile_digest"]
         and brain["provenance"]["sha256"] == second_brain.key([
             owner["brain_sha"], owner["source_sha"], owner["plan_id"], owner["profile_digest"]]),
         "REFERENCE_BINDING")
    return {"mode": "c17", "backend": "C17 CPU", "scope": SCOPE,
            "brain_sha256": owner["brain_sha"], "source_sha256": owner["source_sha"],
            "plan_id": owner["plan_id"], "profile_digest": owner["profile_digest"],
            "budget_mib": owner["budget_mib"], "receipt_status": receipt["status"],
            "evidence": "EXPERIMENTAL_EXACT_BOUND_BRAIN_ONLY", "truth": None}


def alive(session, port):
    need(session.mode == "c17" and not session.stopping and session.proc.poll() is None
         and type(port) is int and 1 <= port <= 65535
         and session.ready_port == port, "CHILD_NOT_READY")


def exchange(session, port, path, *, token=None, body=None):
    alive(session, port)
    need((path, body is not None, token is not None) in (
        ("/", False, False), ("/converter-state", False, True),
        ("/converter/run", True, True)), "OPERATION_EXCLUDED")
    host = f"127.0.0.1:{port}"
    headers = {"Host": host}
    if token is not None:
        headers["X-BCE-Session"] = token
    if body is not None:
        headers.update({"Origin": "http://" + host, "Content-Type": "application/json"})
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120 if body is not None else 5)
    try:
        conn.request("POST" if body is not None else "GET", path, body=body, headers=headers)
        response = conn.getresponse()
        need(response.status == 200, {400: "HTTP_400_REFUSED", 403: "HTTP_403_REFUSED",
             404: "HTTP_404_UNAVAILABLE"}.get(response.status, "HTTP_UNEXPECTED"))
        lengths = response.headers.get_all("Content-Length") or []
        expected_type = "text/html; charset=utf-8" if path == "/" else "application/json"
        cap = 65536 if path == "/" else RESPONSE_MAX
        need(response.headers.get_all("Content-Type") == [expected_type]
             and not response.headers.get_all("Transfer-Encoding")
             and len(lengths) == 1 and re.fullmatch(r"[0-9]{1,7}", lengths[0])
             and 0 < int(lengths[0]) <= cap, "RESPONSE_ENVELOPE")
        raw = response.read(int(lengths[0]))
        need(len(raw) == int(lengths[0]), "INCOMPLETE_RESPONSE")
        alive(session, port)
        return raw
    finally:
        conn.close()


def result_projection(value, binding):
    need(type(value) is dict and "truth" in value and value["truth"] is None,
         "RESULT_TRUTH_MISMATCH")
    status = value.get("status", "UNKNOWN")
    route = value.get("route", "UNKNOWN")
    need(type(status) is str and type(route) is str, "RESULT_SCHEMA")
    need(status in ("EXPERIMENTAL_GENERATION", "GENERATION_REFUSED", "REFUSED", "UNKNOWN", "CANCELLED")
         and route in ("NEURAL_C17", "C17", "UNKNOWN"), "RESULT_ROUTE_OR_STATUS")
    need(value.get("persisted", False) is False, "PERSISTENCE_MISMATCH")
    out = {"schema": SCHEMA, "status": status, "route": route, "truth": None,
           "binding": binding}
    for field, permitted in (("observation_state", ("PENDING", "VERIFIED", "REFUSED")),):
        if field in value:
            need(value[field] in permitted, "RESULT_SCHEMA")
            out[field] = value[field]
    if "provisional" in value:
        need(type(value["provisional"]) is bool, "RESULT_SCHEMA")
        out["provisional"] = value["provisional"]
    if status != "EXPERIMENTAL_GENERATION":
        out["outcome"] = "NOT_SUCCESS"
        return out
    need(route == "NEURAL_C17", "RESULT_ROUTE_OR_STATUS")
    result = value.get("result")
    need(type(result) is dict and result.get("status") == status
         and type(result.get("text")) is str
         and result.get("stop_reason") in ("TOKEN_LIMIT", "CONTEXT_LIMIT", "EOS"),
         "RESULT_SCHEMA")
    for name in ("selected_ids", "generated_ids"):
        ids = result.get(name)
        need(type(ids) is list and len(ids) <= 512 and all(type(i) is int and i >= 0 for i in ids),
             "RESULT_IDS")
    out["result"] = {k: result[k] for k in ("status", "text", "stop_reason", "selected_ids", "generated_ids")}
    out["outcome"] = "COMPLETED_EXPERIMENTAL"
    return out


def operate(session, owner, body):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        need(session.proc.poll() is None, "CHILD_EXITED")
        try:
            event, _ = session.events.get(timeout=.25)
        except queue.Empty:
            continue
        need(event == "ready", "CHILD_READINESS_HOLD")
        break
    else:
        raise Hold("STARTUP_TIMEOUT")
    port = session.ready_port
    tokens = TOKEN.findall(exchange(session, port, "/"))
    need(len(tokens) == 1, "SESSION_TOKEN_MISSING_OR_AMBIGUOUS")
    token = tokens[0].decode("ascii")
    binding = identity(strict(exchange(session, port, "/converter-state", token=token)), owner)
    if body is None:
        return {"schema": SCHEMA, "outcome": "READY_EXPERIMENTAL", "status": "LOADED_EXPERIMENTAL",
                "operations": ["capabilities", "generate"], "binding": binding, "truth": None}
    # Exactly one POST. Transport or validation failure after dispatch is not replayable.
    try:
        return result_projection(strict(exchange(session, port, "/converter/run", token=token, body=body)), binding)
    except Hold as exc:
        if str(exc) in ("HTTP_400_REFUSED", "HTTP_403_REFUSED", "HTTP_404_UNAVAILABLE"):
            raise
        raise Hold("UNKNOWN_OUTCOME_NO_REPLAY") from None
    except (OSError, ValueError, http.client.HTTPException, RecursionError, KeyboardInterrupt):
        raise Hold("UNKNOWN_OUTCOME_NO_REPLAY") from None


def execute(owner, operation, raw=b""):
    need(operation in ("capabilities", "generate"), "OPERATION_EXCLUDED")
    need(owner.get("mode") == "c17" and owner.get("scope") == SCOPE, "ROUTE_EXCLUDED")
    for k in ("brain_sha", "source_sha", "plan_id", "profile_digest"):
        need(type(owner.get(k)) is str and DIGEST.fullmatch(owner[k]), "OWNER_DIGEST")
    need(type(owner.get("budget_mib")) is int and 1 <= owner["budget_mib"] <= 128, "OWNER_BUDGET")
    body = generation_body(raw) if operation == "generate" else None
    import start_center as center
    need(center.arena_converter.scope_label() == SCOPE, "INSTALLED_SCOPE_NOT_ADMITTED")
    args = center.command_for({"mode": "C17 — Brain", "workspace": owner["workspace"],
                               "input": owner["brain"], "digest": owner["brain_sha"],
                               "profile": owner["profile"], "budget": str(owner["budget_mib"]),
                               "create": False, "target": ""})
    session = center.Session(args)
    try:
        return operate(session, owner, body)
    finally:
        session.stop()
        try:
            session.proc.wait(timeout=150)
        except subprocess.TimeoutExpired:
            raise Hold("SHUTDOWN_PENDING_OWNER_RECONCILE_NO_REPLAY") from None
        failed = sys.exc_info()[0] is not None
        code = session.finish()
        if not failed:
            need(code == 0, "CHILD_EXIT_HOLD_NO_REPLAY")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Hold("INVALID_CLI_ARGUMENTS")


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=("capabilities", "generate"))
    parser.add_argument("--mode", required=True, choices=["c17"])
    parser.add_argument("--scope", required=True, choices=[SCOPE])
    for name in ("workspace", "brain", "brain-sha", "source-sha", "plan-id", "profile", "profile-digest"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--budget-mib", required=True, type=int)
    try:
        owner = vars(parser.parse_args(argv))
        operation = owner.pop("operation")
        raw = sys.stdin.buffer.read(BODY_MAX + 1) if operation == "generate" else b""
        out = execute(owner, operation, raw)
    except Hold as exc:
        out = {"schema": SCHEMA, "outcome": "HOLD", "reason": str(exc), "truth": None}
    except (OSError, ValueError, RuntimeError, TypeError, KeyError, http.client.HTTPException,
            RecursionError, ImportError, KeyboardInterrupt):
        out = {"schema": SCHEMA, "outcome": "HOLD", "reason": "LOCAL_BRIDGE_REFUSED", "truth": None}
    print(json.dumps(out, ensure_ascii=True, allow_nan=False, separators=(",", ":")))
    return 0 if out["outcome"] in ("READY_EXPERIMENTAL", "COMPLETED_EXPERIMENTAL") else 2


if __name__ == "__main__":
    sys.exit(main())

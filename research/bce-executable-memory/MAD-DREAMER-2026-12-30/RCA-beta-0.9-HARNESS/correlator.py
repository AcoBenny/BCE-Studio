"""Read-only RCA/ACE-to-App Server correlation, not an execution coordinator.

Accepts caller-custodied snapshots and a paired RPC request/reply/event stream.
It never dispatches, invokes a verifier, reserves/finishes/refunds a cycle,
creates a journal, authenticates the source, or emits a host admission receipt.
"""
import hashlib
import re

from transport import load_observer

HEX = re.compile(r"[0-9a-f]{64}\Z")
CAP_KEYS = {"token_cap", "action_cap", "time_cap_ms"}


class CorrelationHold(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise CorrelationHold(code)


def obj(x):
    need(isinstance(x, dict), "INVALID_OBJECT")
    return x


def ident(x):
    need(isinstance(x, str) and 0 < len(x) <= 1024, "INVALID_ID")
    return x


def digest(x):
    return hashlib.sha256(ident(x).encode("utf-8")).hexdigest()


def hexhash(x):
    need(isinstance(x, str) and HEX.fullmatch(x) is not None, "INVALID_DIGEST")
    return x


def count(x):
    need(type(x) is int and x >= 0, "INVALID_COUNT")
    return x


def status_view(value):
    s = obj(value)
    need(s.get("assurance") == "LOCAL_GUIDED_METADATA_ONLY"
         and s.get("final_acceptance") is False, "INVALID_BRIDGE_STATUS")
    ace, rca = obj(s.get("ace")), obj(s.get("rca"))
    pending = ace.get("pending")
    need(isinstance(pending, list) and all(isinstance(x, str) for x in pending),
         "INVALID_PENDING")
    v = {
        "owner_lock": ident(ace.get("owner_lock")), "plan_id": ident(ace.get("plan_id")),
        "ace_reserved": count(ace.get("reserved_units")),
        "ace_remaining": count(ace.get("remaining_units")), "pending": list(pending),
        "rca_spent": count(rca.get("spent")), "rca_cap": count(rca.get("cap")),
        "rca_status": ident(rca.get("status")), "decision": ident(s.get("decision")),
        "checkpoint": hexhash(s.get("checkpoint")),
    }
    need(v["rca_spent"] <= v["rca_cap"], "RCA_CAP_EXCEEDED")
    return v


def validate_reservation(before, reserve_result, pending, auth):
    b, p = status_view(before), status_view(pending)
    rr, a = obj(reserve_result), obj(auth)
    r = obj(rr.get("reservation"))
    attempt = hexhash(r.get("attempt"))
    ticket = count(r.get("ticket"))
    need(b["decision"] == "CONTINUE" and b["rca_status"] == "CONTINUE"
         and not b["pending"], "BEFORE_NOT_READY")
    need(p["pending"] == [attempt] and p["rca_status"] == "PENDING"
         and p["decision"] == "HOLD_RECONCILE", "MISSING_PENDING_FENCE")
    need((b["owner_lock"], b["plan_id"], b["rca_cap"]) ==
         (p["owner_lock"], p["plan_id"], p["rca_cap"]), "OWNER_OR_CAP_DRIFT")
    need(p["ace_reserved"] == b["ace_reserved"] + 1
         and p["ace_remaining"] == b["ace_remaining"] - 1
         and p["rca_spent"] == b["rca_spent"] + 1, "COUNTER_MISMATCH")
    need(count(rr.get("ace_remaining")) == p["ace_remaining"]
         and count(rr.get("rca_spent")) == p["rca_spent"]
         and rr.get("checkpoint") == p["checkpoint"]
         and p["checkpoint"] != b["checkpoint"] and rr.get("dispatch") == "CALLER_ONLY"
         and rr.get("host_activation") == "NOT_VERIFIED", "RESERVE_RECEIPT_MISMATCH")
    need(a.get("owner_lock") == b["owner_lock"] and a.get("plan_id") == b["plan_id"]
         and a.get("question") == r.get("question") and a.get("strategy") == r.get("route")
         and a.get("action") == "research"
         and ident(a.get("receipt")) == ident(r.get("authorization_ref")), "AUTH_BINDING")
    control = obj(a.get("cognitive_control"))
    need(control.get("provider") == "AI-Psychiatry" and control.get("decision") == "CONTINUE",
         "COGNITIVE_VETO")
    ident(control.get("control"))
    ident(control.get("ref"))
    return b, p, attempt, ticket


def validate_rpc(request, response, projection):
    q, r, v = obj(request), obj(response), obj(projection)
    rpc = q.get("id")
    need((type(rpc) is int or (isinstance(rpc, str) and 0 < len(rpc) <= 1024))
         and type(r.get("id")) is type(rpc) and r.get("id") == rpc
         and q.get("method") == "turn/start" and r.get("error") is None, "RPC_BINDING")
    params = obj(q.get("params"))
    thread = ident(params.get("threadId"))
    turn = ident(obj(obj(r.get("result")).get("turn")).get("id"))
    need(obj(v.get("thread")).get("thread_sha256") == digest(thread)
         and v.get("turn_sha256") == digest(turn), "NATIVE_EVENT_BINDING")
    need(v.get("decision") == "PARTIAL_DIAGNOSTIC" and v.get("turn_status") == "completed",
         "INCOMPLETE_NATIVE_PROJECTION")
    # A model override is only a request field, never an executed model build.
    requested = params.get("model")
    return {"thread_sha256": digest(thread), "turn_sha256": digest(turn),
            "rpc_id_sha256": digest(str(rpc)),
            "requested_model_sha256": digest(requested) if requested is not None else None}


def compare_reported_caps(projection, caps):
    c = obj(caps)
    need(set(c) == CAP_KEYS and all(type(x) is int and x > 0 for x in c.values()),
         "INVALID_REQUESTED_CAPS")
    u = obj(projection.get("reported_thread_total_tokens"))
    tokens = count(u.get("inputTokens")) + count(u.get("outputTokens"))
    duration = count(projection.get("reported_turn_duration_ms"))
    items = count(projection.get("observed_action_like_start_items"))
    return {"requested_caps": dict(c), "reported_thread_input_plus_output": tokens,
            "reported_turn_duration_ms": duration, "observed_action_like_items": items,
            "reported_tokens_above_requested_cap": tokens > c["token_cap"],
            "reported_duration_above_requested_cap": duration > c["time_cap_ms"],
            "item_instances_above_requested_action_cap": items > c["action_cap"],
            "hard_resource_caps": "NOT_VERIFIED",
            "full_host_action_count": "UNKNOWN"}


def validate_after(p, finished):
    f = status_view(finished)
    need((p["owner_lock"], p["plan_id"], p["rca_cap"], p["ace_reserved"],
          p["ace_remaining"], p["rca_spent"]) ==
         (f["owner_lock"], f["plan_id"], f["rca_cap"], f["ace_reserved"],
          f["ace_remaining"], f["rca_spent"]), "FINISH_COUNTER_DRIFT_OR_RESET")
    need(not f["pending"] and f["rca_status"] not in
         ("PENDING", "HOLD_PENDING", "HOLD_CHECKPOINT")
         and f["decision"] != "HOLD_RECONCILE"
         and f["checkpoint"] != p["checkpoint"], "UNCERTAIN_FINISH_NO_REPLAY")
    return f


class CorrelationRun:
    """One bounded diagnostic chain, no durable state or budget authority.

    The external coordinator calls prepare BEFORE dispatch of the bound RPC,
    observes the reply/events, then confirms its independently verified finish.
    This ordering is enforced in this process only, not authenticated externally.
    Other paths HOLD rather than dispatch, retry, refund, or reset anything.
    """
    def __init__(self, observer_path):
        self.obs = load_observer(observer_path)
        self.last = None
        self.active = None
        self.attempts = set()
        self.turns = set()
        self.closed = False

    def _hold(self):
        self.closed = True
        return {"decision": "HOLD_CORRELATION", "no_replay": True,
                "p03_execution_authorized": False}

    def prepare(self, *, before, reserve_result, pending, auth, rpc_request, resource_caps):
        if self.closed or self.active is not None:
            return self._hold()
        try:
            b, p, attempt, ticket = validate_reservation(before, reserve_result, pending, auth)
            need(self.last is None or b == self.last, "CHAIN_DRIFT_OR_RESET")
            need(attempt not in self.attempts, "REPLAYED_RESERVATION")
            q = obj(rpc_request)
            rpc = q.get("id")
            need(q.get("method") == "turn/start" and
                 (type(rpc) is int or (isinstance(rpc, str) and 0 < len(rpc) <= 1024)),
                 "INVALID_PREBOUND_RPC")
            params = obj(q.get("params"))
            # Retain exactly the correlation keys, not input, prompts or other params.
            projected = {"threadId": ident(params.get("threadId"))}
            if params.get("model") is not None:
                projected["model"] = ident(params["model"])
            caps = obj(resource_caps)
            need(set(caps) == CAP_KEYS and all(type(x) is int and x > 0 for x in caps.values()),
                 "INVALID_REQUESTED_CAPS")
            self.active = (b, p, attempt, ticket,
                           {"method": "turn/start", "id": rpc, "params": projected}, dict(caps))
            return {"decision": "BOUND_PENDING_METADATA_ONLY", "attempt_sha256": digest(attempt),
                    "ticket": ticket, "rpc_id_sha256": digest(str(rpc)),
                    "thread_sha256": digest(projected["threadId"]),
                    "checkpoint_reserved": p["checkpoint"], "p03_execution_authorized": False}
        except (CorrelationHold, KeyError, TypeError, UnicodeError):
            return self._hold()

    def complete(self, *, rpc_response, native_lines, finished):
        if self.closed or self.active is None:
            return self._hold()
        try:
            b, p, attempt, ticket, request, caps = self.active
            projection = self.obs.observe(native_lines)
            wire = validate_rpc(request, rpc_response, projection)
            need(wire["turn_sha256"] not in self.turns, "REPLAYED_TURN")
            budgets = compare_reported_caps(projection, caps)
            # Never finish the reservation here. The owner coordinator retains
            # control of its separately authorized verifier and journal.
            f = validate_after(p, finished)
            self.last = f
            self.active = None
            self.attempts.add(attempt)
            self.turns.add(wire["turn_sha256"])
            if any(budgets[k] for k in ("reported_tokens_above_requested_cap",
                                        "reported_duration_above_requested_cap",
                                        "item_instances_above_requested_action_cap")):
                self.closed = True
                decision = "HOLD_REPORTED_THRESHOLD"
            else:
                decision = "PARTIAL_CORRELATION_ONLY"
            return {
                "decision": decision, "source_provenance": "CALLER_CUSTODIED_UNAUTHENTICATED",
                "attempt_sha256": digest(attempt), "ticket": ticket, "wire": wire,
                "checkpoint_before": b["checkpoint"], "checkpoint_reserved": p["checkpoint"],
                "checkpoint_after": f["checkpoint"],
                "ace_reserved_before": b["ace_reserved"], "ace_reserved_after": f["ace_reserved"],
                "ace_remaining_before": b["ace_remaining"], "ace_remaining_after": f["ace_remaining"],
                "rca_spent_before": b["rca_spent"], "rca_spent_after": f["rca_spent"],
                "rca_cap": f["rca_cap"], "resource_comparison": budgets,
                "observed_model_reroute_notifications": projection["observed_model_reroute_notifications"],
                "configured_model_sha256": projection["thread"]["configured_model_sha256"],
                "session_sha256": projection["thread"]["session_sha256"],
                "ephemeral": projection["thread"]["ephemeral"],
                "exact_model_build": "UNKNOWN", "memory_isolation": "NOT_VERIFIED",
                "coordinator_control": "CALLER_METADATA_ONLY",
                "rca_host_intervention": "NOT_VERIFIED",
                "p03_execution_authorized": False,
            }
        except (CorrelationHold, self.obs.InvalidTrace, KeyError, TypeError, UnicodeError):
            return self._hold()

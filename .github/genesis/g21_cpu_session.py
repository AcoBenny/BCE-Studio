"""Fixed read-only checks on the already admitted private loopback session."""
import json

STEPS = ("missing_auth", "owner_separation", "foreign_origin", "catalog", "cpu_profile", "empty_store")
PROFILE = dict(schema="BCE-GENESIS-G16.8R-1", delivery="G16.9R_WINDOWS_PORTABLE_EXPERIMENTAL",
               owner_shutdown="SEPARATE_OWNER_BEARER", stopping=False, roles=["Rapid"],
               role_status="CONFIGURED_NOT_ADMITTED", device="CPU", model_formats=["GGUF"],
               admission="ORIGINAL_PER_REQUEST", native_model_admitted=False,
               runtime="LLAMA_CPP_B13667", gpu="HOLD_BACKEND_UNBOUND", stream=True,
               cancellation="REQUEST_ID_OR_DISCONNECT", temperature=0, seed=1,
               persistent=False, prefix_kv=False, tools="UNSUPPORTED", tool_execution=False,
               plan_authority=False, model_downloads=False)
CATALOG = dict(object="list", data=[dict(id="Rapid", object="model", created=0, owned_by="local",
                                         admission="CONFIGURED_NOT_ADMITTED")])


def exact(actual, expected):
    return json.dumps(actual, sort_keys=True, allow_nan=False) == json.dumps(expected, sort_keys=True)


def profile(cap):
    return (type(cap) is dict and exact({k: cap.get(k) for k in PROFILE}, PROFILE)
            and type(cap.get("context_profiles")) is list and 512 in cap["context_profiles"]
            and all(type(i) is int for i in cap["context_profiles"])
            and type(cap.get("max_output")) is int and cap["max_output"] >= 64)


def preflight(http, port, api, owner, store):
    """Call only after original setup, ACL reads and independent empty store open."""
    results = dict.fromkeys(STEPS, "NOT_RUN")
    step = "session"
    try:
        if not (type(port) is int and 1 <= port <= 65535 and type(api) is type(owner) is str
                and api and owner and api != owner):
            raise ValueError
        for step, key, extra, status, code in (
            ("missing_auth", None, None, 401, "HOLD_AUTH"),
            ("owner_separation", owner, None, 401, "HOLD_AUTH"),
            ("foreign_origin", api, {"Origin": "https://example.invalid"}, 403, "HOLD_ORIGIN"),
        ):
            rc, obj = http(port, "GET", "/v1/models", key, extra=extra, timeout=10)
            if rc != status or obj != {"error": dict(code=code, message=code, type="bce_hold")}:
                raise ValueError
            results[step] = "MATCH"
        step = "catalog"
        rc, obj = http(port, "GET", "/v1/models", api, timeout=10)
        if rc != 200 or not exact(obj, CATALOG):
            raise ValueError
        results[step] = "MATCH"
        step = "cpu_profile"
        rc, obj = http(port, "GET", "/v1/bce/capabilities", api, timeout=10)
        if rc != 200 or not profile(obj):
            raise ValueError
        results[step] = "MATCH"
        step = "empty_store"
        if store.inventory(0) != []:
            raise ValueError
        results[step] = "MATCH"
    except Exception:
        if step in results:
            results[step] = "HOLD"
        return dict(checks=results, first_failure=step)
    return dict(checks=results, first_failure="NONE")


def matched(row):
    return row == dict(checks=dict.fromkeys(STEPS, "MATCH"), first_failure="NONE")


def startup_scope(diagnosis, order, rc, owner):
    """Separate refusal evidence. No disposal authority and never normal cleanup."""
    early = diagnosis.get("startup")
    if early is None:
        return "NOT_APPLICABLE"
    if (diagnosis.get("configured") is False and diagnosis.get("first_failure") != "NONE"
            and rc == 2 and owner.get("cleanup") == "PASS" and owner.get("release") == "NOT_STARTED"
            and owner.get("status") == "HOLD"
            and order == dict(events=[], fault="NONE", attempts=0, real_dispatches=None,
                              effect="UNOBSERVED", status="UNOBSERVED", owned_exit=False,
                              task_bound=False, signal_count=0)
            and early == dict(credentials=dict(api="NOT_CREATED", owner="NOT_CREATED"),
                              directories=dict.fromkeys(("work", "policy", "workspace", "session"), "ABSENT"),
                              store="CREATED_EMPTY", cleanup="RETURNED_TRUE", disposal="WITHHELD")):
        return "SCOPED_PRE_CREDENTIAL"
    return "HOLD"


def recovery(*, released, stopped, clean, retained, fault):
    """Only a restricted disposition. The original owner and disposal checks remain mandatory."""
    if released is not True:
        return "WITHHOLD_RELEASE_UNCONFIRMED"
    if stopped is not True or clean is not True:
        return "WITHHOLD_OWNER_OR_CLEANUP"
    if retained is not True:
        return "WITHHOLD_RETENTION"
    return "REVALIDATE" if fault == "NONE" else "WITHHOLD_QUALIFICATION"

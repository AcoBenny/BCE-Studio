"""GENESIS G03: bounded canonical records and a pure scalar reference oracle.

No file/network/DB/FFI/LLM execution, dispatch, optimizer or cache. Identity is
not authentication, evidence of dependency completeness, or product admission.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from fractions import Fraction

SCHEMA = "BCE-GENESIS-CELL-1"
CALL_SCHEMA = "BCE-GENESIS-INVOCATION-1"
CONTEXT_SCHEMA = "BCE-GENESIS-CURRENT-1"
RESULT_SCHEMA = "BCE-GENESIS-RESULT-1"
SCOPE = "GENESIS_EXPERIMENTAL_V1"
AUTHORITY = "REFERENCE_ONLY_NOT_ADMITTED"
MAX_RECORD_BYTES = 32768
MAX_DEPTH = 10
MAX_NODES = 1024
MAX_CONTAINER = 64
MAX_TEXT = 256
MAX_INPUTS = 8
MAX_PARAMETERS = 8
MAX_DEPENDENCIES = 16
MAX_EFFECTS = 16
MAX_EVIDENCE = 8
MIN_I64 = -(1 << 63)
MAX_I64 = (1 << 63) - 1
TYPES = frozenset(("I64", "BOOL", "RAT", "REF"))
KINDS = frozenset(("PURE", "EFFECT", "OPAQUE"))
STATUSES = frozenset(("EXACT", "NEURAL", "UNKNOWN", "CONFLICT", "HOLD", "FAILED"))
# These identities are descriptive. No op name ever resolves to a caller function.
# kind-domain signature: (domain, positional inputs, output, named parameters)
PURE_OPS = {
    "i64.add": ("I64_CHECKED_V1", ("I64", "I64"), "I64", {}),
    "i64.sub": ("I64_CHECKED_V1", ("I64", "I64"), "I64", {}),
    "i64.mul": ("I64_CHECKED_V1", ("I64", "I64"), "I64", {}),
    "i64.div_floor": ("I64_CHECKED_V1", ("I64", "I64"), "I64", {}),
    "i64.add_const": ("I64_CHECKED_V1", ("I64",), "I64", {"constant": "I64"}),
    "i64.eq": ("I64_CHECKED_V1", ("I64", "I64"), "BOOL", {}),
    "bool.not": ("BOOL_V1", ("BOOL",), "BOOL", {}),
    "rat.add": ("RAT_I64_NORMAL_V1", ("RAT", "RAT"), "RAT", {}),
    "rat.mul": ("RAT_I64_NORMAL_V1", ("RAT", "RAT"), "RAT", {}),
}
OPAQUE_KEYS = frozenset((
    "model_sha256", "tokenizer_sha256", "template_sha256", "tokens_positions_sha256",
    "precision_context_sha256", "kv_layout_sha256", "sampling_stop_sha256",
    "adapters_sha256", "tools_environment_sha256", "role",
))
DEF_FIELDS = frozenset((
    "schema", "kind", "domain", "op", "revision_sha256", "code_sha256", "abi_sha256",
    "runtime_sha256", "policy_sha256", "scope", "device", "inputs", "output", "parameters",
))
CALL_FIELDS = frozenset((
    "schema", "scope", "definition_sha256", "owner_sha256", "snapshot_sha256",
    "inputs", "dependencies", "effects", "opaque_binding",
))
CURRENT_FIELDS = frozenset((
    "schema", "scope", "definition_sha256", "owner_sha256", "snapshot_sha256",
    "dependencies", "effects",
))
RESULT_FIELDS = frozenset((
    "schema", "scope", "invocation_sha256", "status", "reason",
    "value", "value_sha256", "evidence", "authority",
))
REASONS = {
    "EXACT": frozenset(("REFERENCE_EVALUATED",)),
    "NEURAL": frozenset(("OPAQUE_OBSERVATION_UNVERIFIED",)),
    "UNKNOWN": frozenset(("INSUFFICIENT_EVIDENCE",)),
    "CONFLICT": frozenset(("INCOMPATIBLE_EVIDENCE",)),
    "HOLD": frozenset(("CURRENT_SCOPE_MISMATCH", "INPUT_IDENTITY_MISMATCH",
                       "NON_PURE_NOT_EXECUTED", "DOMAIN_OVERFLOW", "DOMAIN_ZERO_DIVISOR",
                       "CAPABILITY_UNAVAILABLE", "INCOMPLETE_DEPENDENCIES")),
    "FAILED": frozenset(("EXECUTION_ERROR", "UNKNOWN_EFFECT")),
}
_HEX = re.compile(r"[0-9a-f]{64}", re.ASCII)
_NAME = re.compile(r"[a-z][a-z0-9_.-]{0,62}", re.ASCII)


class ContractError(ValueError):
    """Invalid or out-of-envelope record; no receipt or identity is issued."""


class DomainHold(Exception):
    """The valid pure invocation has no result in the restricted domain."""


def _require(ok, reason):
    if not ok:
        raise ContractError(reason)


def _i64(n):
    return type(n) is int and MIN_I64 <= n <= MAX_I64


def _text(s):
    _require(type(s) is str and len(s) <= MAX_TEXT, "TEXT_BOUND")
    try:
        _require(len(s.encode("utf-8", "strict")) <= MAX_TEXT, "TEXT_BOUND")
    except UnicodeError as exc:
        raise ContractError("INVALID_UNICODE") from exc


def _check_tree(value):
    """Bound allocation/work before serializing; no duck types, floats or cycles."""
    count = 0

    def visit(x, depth):
        nonlocal count
        count += 1
        _require(depth <= MAX_DEPTH and count <= MAX_NODES, "TREE_BOUND")
        t = type(x)
        if t is dict:
            _require(len(x) <= MAX_CONTAINER, "OBJECT_BOUND")
            for k, v in x.items():
                _text(k)
                count += 1
                _require(count <= MAX_NODES, "TREE_BOUND")
                visit(v, depth+1)
        elif t is list:
            _require(len(x) <= MAX_CONTAINER, "ARRAY_BOUND")
            for v in x:
                visit(v, depth+1)
        elif t is str:
            _text(x)
        elif t is int:
            _require(_i64(x), "INTEGER_BOUND")
        elif t is bool or x is None:
            pass
        else:
            raise ContractError("UNSUPPORTED_JSON_TYPE")
    visit(value, 0)


def canonical_bytes(value):
    """C13-style canonical JSON. UTF-8/ASCII escapes; no Unicode normalization."""
    _check_tree(value)
    out = json.dumps(value, ensure_ascii=True, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("ascii")
    _require(len(out) <= MAX_RECORD_BYTES, "RECORD_BYTES_BOUND")
    return out


def _pairs(pairs):
    _require(len(pairs) <= MAX_CONTAINER, "OBJECT_BOUND")
    obj = {}
    for k, v in pairs:
        _require(k not in obj, "DUPLICATE_KEY")
        obj[k] = v
    return obj


def _parse_int(token):
    _require(len(token) <= 20, "INTEGER_BOUND")
    n = int(token)
    _require(_i64(n), "INTEGER_BOUND")
    return n


def _reject_number(_):
    raise ContractError("NON_INTEGER_JSON_NUMBER")


def load_canonical(raw):
    """Strict canonical UTF-8 bytes only; schema-specific validation is separate."""
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_RECORD_BYTES, "WIRE_BYTES_BOUND")
    try:
        result = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=_pairs,
                            parse_int=_parse_int, parse_float=_reject_number,
                            parse_constant=_reject_number)
    except (UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        raise ContractError("INVALID_JSON") from exc
    _require(canonical_bytes(result) == raw, "NON_CANONICAL_WIRE")
    return result


def _snapshot(record):
    # Return detached, bounded JSON data. No retention of caller mutable containers.
    return load_canonical(canonical_bytes(record))


def _digest(tag, payload):
    # Domain separation avoids cross-record ambiguity. Not collision-proof.
    # Tag is a fixed internal constant, not caller data.
    return hashlib.sha256(tag.encode("ascii") + b"\x00" + canonical_bytes(payload)).hexdigest()


def _fields(obj, keys):
    _require(type(obj) is dict and obj.keys() == keys, "FIELDS")


def _sha(x):
    _require(type(x) is str and _HEX.fullmatch(x) is not None, "SHA256")


def _name(x):
    _require(type(x) is str and _NAME.fullmatch(x) is not None, "NAME")


def _array(x, limit):
    _require(type(x) is list and len(x) <= limit, "LIST_BOUND")


def _enum(x, allowed, reason):
    _require(type(x) is str and x in allowed, reason)


def _type(t):
    _enum(t, TYPES, "TYPE")


def _spec(spec):
    _fields(spec, {"type", "shape"})
    _type(spec["type"])
    _require(type(spec["shape"]) is list and not spec["shape"], "SCALAR_ONLY")
    return spec["type"]


def _value(value):
    _fields(value, {"type", "value"})
    t, v = value["type"], value["value"]
    _type(t)
    if t == "I64":
        _require(_i64(v), "I64")
    elif t == "BOOL":
        _require(type(v) is bool, "BOOL")
    elif t == "RAT":
        _require(type(v) is list and len(v) == 2, "RAT_SHAPE")
        n, d = v
        _require(_i64(n) and _i64(d) and d > 0 and math.gcd(n, d) == 1, "RAT_CANONICAL")
    else:
        _sha(v)
    return t


def value_id(value):
    v = _snapshot(value)
    _value(v)
    return _digest("GENESIS-VALUE-1", v)


def _definition(d):
    _fields(d, DEF_FIELDS)
    _require(d["schema"] == SCHEMA and d["scope"] == SCOPE, "DEFINITION_VERSION_SCOPE")
    _enum(d["kind"], KINDS, "KIND")
    _name(d["op"])
    for k in ("revision_sha256", "code_sha256", "abi_sha256", "runtime_sha256", "policy_sha256"):
        _sha(d[k])
    _enum(d["device"], ("CPU", "GPU"), "DEVICE")
    _array(d["inputs"], MAX_INPUTS)
    ins = tuple(_spec(s) for s in d["inputs"])
    out = _spec(d["output"])
    p = d["parameters"]
    _require(type(p) is dict and len(p) <= MAX_PARAMETERS, "PARAMETERS")
    for k, v in p.items():
        _name(k)
        _value(v)
    if d["kind"] == "PURE":
        _require(d["device"] == "CPU", "REFERENCE_CPU_ONLY")
        sig = PURE_OPS.get(d["op"])
        _require(sig is not None, "UNSUPPORTED_PURE_OP")
        dom, args, result, params = sig
        _require(d["domain"] == dom and ins == args and out == result, "PURE_SIGNATURE")
        _require(p.keys() == params.keys() and all(p[k]["type"] == t for k,t in params.items()),
                 "PURE_PARAMETERS")
    elif d["kind"] == "EFFECT":
        _require(d["domain"] == "EXTERNAL_EFFECT_V1", "EFFECT_DOMAIN")
    else:
        _require(d["domain"] == "OPAQUE_NEURAL_V1" and out == "REF", "OPAQUE_DOMAIN")
    return d


def definition_id(definition):
    d = _definition(_snapshot(definition))
    return _digest("GENESIS-DEFINITION-1", d)


def _dependencies(deps):
    _array(deps, MAX_DEPENDENCIES)
    previous = None
    for dep in deps:
        _fields(dep, {"kind", "id_sha256", "revision_sha256"})
        _enum(dep["kind"], ("VALUE", "ABSENCE", "RANGE"), "DEPENDENCY_KIND")
        _sha(dep["id_sha256"])
        _sha(dep["revision_sha256"])
        key = (dep["kind"], dep["id_sha256"])
        _require(previous is None or previous < key, "DEPENDENCY_ORDER_OR_DUP")
        previous = key


def _effects(effects):
    _array(effects, MAX_EFFECTS)
    seen = set()
    for eff in effects:
        _fields(eff, {"mode", "id_sha256", "revision_sha256"})
        _enum(eff["mode"], ("READ", "WRITE"), "EFFECT_MODE")
        _sha(eff["id_sha256"])
        _sha(eff["revision_sha256"])
        _require(eff["id_sha256"] not in seen, "EFFECT_DUP")
        seen.add(eff["id_sha256"])


def _opaque(binding):
    _fields(binding, OPAQUE_KEYS)
    _enum(binding["role"], ("Rapid", "Mediu", "Complex"), "OPAQUE_ROLE")
    for k in OPAQUE_KEYS - {"role"}:
        _sha(binding[k])


def _invocation(d, inv):
    _fields(inv, CALL_FIELDS)
    _require(inv["schema"] == CALL_SCHEMA and inv["scope"] == SCOPE, "INVOCATION_VERSION_SCOPE")
    _require(inv["definition_sha256"] == _digest("GENESIS-DEFINITION-1", d), "DEFINITION_BINDING")
    _sha(inv["owner_sha256"])
    _sha(inv["snapshot_sha256"])
    _array(inv["inputs"], MAX_INPUTS)
    _require(len(inv["inputs"]) == len(d["inputs"]), "INPUT_COUNT")
    for item, spec in zip(inv["inputs"], d["inputs"]):
        _fields(item, {"type", "value_sha256"})
        _require(item["type"] == spec["type"], "INPUT_TYPE")
        _sha(item["value_sha256"])
    _dependencies(inv["dependencies"])
    _effects(inv["effects"])
    if d["kind"] == "PURE":
        _require(not inv["effects"] and inv["opaque_binding"] is None, "PURE_EFFECT_OR_OPAQUE")
    elif d["kind"] == "EFFECT":
        _require(bool(inv["effects"]) and inv["opaque_binding"] is None, "EFFECT_BINDING")
    else:
        _opaque(inv["opaque_binding"])
    return inv


def _records(definition, invocation):
    d = _definition(_snapshot(definition))
    inv = _invocation(d, _snapshot(invocation))
    return d, inv


def invocation_id(definition, invocation):
    _, inv = _records(definition, invocation)
    return _digest("GENESIS-INVOCATION-1", inv)


def _current(current):
    _fields(current, CURRENT_FIELDS)
    _require(current["schema"] == CONTEXT_SCHEMA and current["scope"] == SCOPE,
             "CURRENT_VERSION_SCOPE")
    for k in ("definition_sha256", "owner_sha256", "snapshot_sha256"):
        _sha(current[k])
    _dependencies(current["dependencies"])
    _effects(current["effects"])
    return current


def _evidence(refs):
    _array(refs, MAX_EVIDENCE)
    previous = None
    for ref in refs:
        _sha(ref)
        _require(previous is None or previous < ref, "EVIDENCE_ORDER_OR_DUP")
        previous = ref


def _receipt(d, inv, status, reason, value, evidence):
    value_digest = None if value is None else value_id(value)
    result = {"schema": RESULT_SCHEMA, "scope": SCOPE,
              "invocation_sha256": _digest("GENESIS-INVOCATION-1", inv),
              "status": status, "reason": reason, "value": value,
              "value_sha256": value_digest, "evidence": evidence, "authority": AUTHORITY}
    _validate_result(d, inv, result)
    return _snapshot(result)


def _validate_result(d, inv, r):
    _fields(r, RESULT_FIELDS)
    _require(r["schema"] == RESULT_SCHEMA and r["scope"] == SCOPE and
             r["authority"] == AUTHORITY, "RESULT_VERSION_SCOPE_AUTHORITY")
    _require(r["invocation_sha256"] == _digest("GENESIS-INVOCATION-1", inv), "RESULT_BINDING")
    _enum(r["status"], STATUSES, "STATUS")
    status = r["status"]
    _enum(r["reason"], REASONS[status], "REASON")
    _evidence(r["evidence"])
    if status in ("EXACT", "NEURAL"):
        _require(d["kind"] == ("PURE" if status == "EXACT" else "OPAQUE"), "RESULT_KIND")
        _require(_value(r["value"]) == d["output"]["type"], "RESULT_TYPE")
        _require(r["value_sha256"] == value_id(r["value"]), "RESULT_VALUE_BINDING")
        _require(bool(r["evidence"]), "RESULT_EVIDENCE_MISSING")
    else:
        _require(r["value"] is None and r["value_sha256"] is None, "NON_VALUE_STATUS")
        if status == "CONFLICT":
            _require(len(r["evidence"]) >= 2, "CONFLICT_EVIDENCE")
    return r


def validate_result(definition, invocation, result):
    """Shape/digest only. A matching receipt never authenticates its producer."""
    d, inv = _records(definition, invocation)
    return _validate_result(d, inv, _snapshot(result))


def result_id(definition, invocation, result):
    return _digest("GENESIS-RESULT-1", validate_result(definition, invocation, result))


def status_receipt(definition, invocation, status, reason, evidence=None):
    """Represent non-value outcomes; no EXACT/NEURAL claim via this API."""
    d, inv = _records(definition, invocation)
    _enum(status, ("UNKNOWN", "CONFLICT", "HOLD", "FAILED"), "NON_VALUE_STATUS")
    refs = [] if evidence is None else _snapshot(evidence)
    return _receipt(d, inv, status, reason, None, refs)


def opaque_observation(definition, invocation, value_ref, evidence):
    """Unverified observation descriptor only; never promotes truth or runs a model."""
    d, inv = _records(definition, invocation)
    return _receipt(d, inv, "NEURAL", "OPAQUE_OBSERVATION_UNVERIFIED",
                    _snapshot(value_ref), _snapshot(evidence))


def _checked(n):
    if not _i64(n):
        raise DomainHold("DOMAIN_OVERFLOW")
    return n


def _run_pure(d, vals):
    op = d["op"]
    raw = [v["value"] for v in vals]
    if op == "i64.add":
        out = _checked(raw[0] + raw[1])
    elif op == "i64.sub":
        out = _checked(raw[0] - raw[1])
    elif op == "i64.mul":
        out = _checked(raw[0] * raw[1])
    elif op == "i64.div_floor":
        if raw[1] == 0:
            raise DomainHold("DOMAIN_ZERO_DIVISOR")
        out = _checked(raw[0] // raw[1])
    elif op == "i64.add_const":
        out = _checked(raw[0] + d["parameters"]["constant"]["value"])
    elif op == "i64.eq":
        out = raw[0] == raw[1]
    elif op == "bool.not":
        out = not raw[0]
    elif op in ("rat.add", "rat.mul"):
        # Inputs are normalized bounded signed i64/positive i64 pairs.
        # Python intermediates are bounded by these two operands; reduction first.
        a, b = (Fraction(n, den) for n, den in raw)
        c = a + b if op == "rat.add" else a * b
        out = [_checked(c.numerator), _checked(c.denominator)]
    else:
        raise ContractError("UNSUPPORTED_PURE_OP")
    return {"type": d["output"]["type"], "value": out}


def reference_evaluate(definition, invocation, values, *, current):
    """Reference-only execution, with independently supplied current expectations.

    Caller must independently authenticate 'current' and complete dependency
    coverage before any real use. G03 verifies exact equality, not authority.
    Never opens a path, dispatches effects or performs neural inference.
    """
    d, inv = _records(definition, invocation)
    ctx = _current(_snapshot(current))
    fields = ("definition_sha256", "owner_sha256", "snapshot_sha256", "dependencies", "effects")
    if any(ctx[k] != inv[k] for k in fields):
        return _receipt(d, inv, "HOLD", "CURRENT_SCOPE_MISMATCH", None, [])
    vals = _snapshot(values)
    _array(vals, MAX_INPUTS)
    _require(len(vals) == len(inv["inputs"]), "INPUT_COUNT")
    for v, ref in zip(vals, inv["inputs"]):
        if _value(v) != ref["type"] or value_id(v) != ref["value_sha256"]:
            return _receipt(d, inv, "HOLD", "INPUT_IDENTITY_MISMATCH", None, [])
    if d["kind"] != "PURE":
        return _receipt(d, inv, "HOLD", "NON_PURE_NOT_EXECUTED", None, [])
    try:
        out = _run_pure(d, vals)
    except DomainHold as exc:
        return _receipt(d, inv, "HOLD", str(exc), None, [])
    # Self-contained reference witness, not independent proof or admission.
    witness = _digest("GENESIS-REFERENCE-WITNESS-1",
                      {"definition_sha256": inv["definition_sha256"],
                       "invocation_sha256": _digest("GENESIS-INVOCATION-1", inv),
                       "value_sha256": value_id(out)})
    return _receipt(d, inv, "EXACT", "REFERENCE_EVALUATED", out, [witness])


def verify_reference_result(definition, invocation, values, *, current, result):
    """Recompute and compare full receipt; never accepts a shape-only EXACT label."""
    supplied = validate_result(definition, invocation, result)
    actual = reference_evaluate(definition, invocation, values, current=current)
    return actual["status"] == "EXACT" and supplied == actual

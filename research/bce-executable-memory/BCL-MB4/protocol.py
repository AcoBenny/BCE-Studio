"""Strict, bounded MB4 interchange. This module imports no candidate or model."""

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

VERSION = "bcl-mb4-v1"
ARMS = ("specialized", "unlearned", "learned", "qwen", "hybrid")
QUOTAS = {"arithmetic_units": 30, "graph_structure": 30, "language": 20,
          "lifecycle": 20, "missing_unsupported": 20}
STATUSES = ("OK", "UNKNOWN", "REFUTED", "CONFLICT", "HOLD", "REJECTED",
            "UNSUPPORTED", "TIMEOUT", "NOT_RUN")
MAX_FILE, MAX_LINE, MAX_DEPTH = 16 * 1024**2, 65536, 16
ID = re.compile(r"[a-z0-9_][a-z0-9_-]{0,47}", re.ASCII)
SHA = re.compile(r"[a-f0-9]{64}", re.ASCII)
RULES = ("ohm-current", "electrical-power", "reach-direct", "reach-recursive", "power-v1")
STATEMENT_KEYS = {"schema_version", "case_id", "family", "group_id", "language", "track", "facts",
                  "source_records", "question", "goal", "operation_script", "budget_profile",
                  "phase", "eligibility_tags"}
GOLD_KEYS = {"case_id", "expected_status", "canonical_matches", "expected_goal", "answer_modality",
             "rationale", "required_invariants", "eligibility_by_arm", "expected_mutation",
             "source_scope", "structural_family"}
INVARIANTS = {"typed_proof", "read_only", "restart_identity", "exact_restore", "explicit_revocation"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ordinary(path):
    return path.is_file() and not path.is_symlink() and not path.is_junction()


def raw_file(path, cap=MAX_FILE):
    require(ordinary(path) and 0 < path.stat().st_size <= cap, "Missing or out-of-bounds ordinary file")
    with path.open("rb") as stream:
        raw = stream.read(cap + 1)
    require(0 < len(raw) <= cap, "File size cap")
    return raw


def exact_fields(value, fields, label):
    require(type(value) is dict and set(value) == fields, f"Unexpected {label} fields")


def text(value, limit=4096):
    return (type(value) is str and 0 < len(value) <= limit and
            all(ord(symbol) >= 32 and ord(symbol) != 127 for symbol in value))


def valid_sha(value):
    return type(value) is str and SHA.fullmatch(value) is not None


def strict(raw, cap=MAX_LINE):
    require(type(raw) is bytes and 0 < len(raw) <= cap, "JSON byte cap")

    def object_pairs(items):
        value = {}
        for key, val in items:
            require(key not in value, "Duplicate JSON key")
            value[key] = val
        return value

    def nonfinite(_value):
        raise ValueError("Nonfinite JSON")

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=object_pairs, parse_constant=nonfinite)
    except (UnicodeError, RecursionError) as err:
        raise ValueError("Invalid UTF-8 or JSON depth") from err
    stack = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        require(depth <= MAX_DEPTH, "JSON depth cap")
        if isinstance(item, dict):
            stack.extend((v, depth + 1) for v in item.values())
        elif isinstance(item, list):
            stack.extend((v, depth + 1) for v in item)
        elif isinstance(item, float):
            require(math.isfinite(item), "Nonfinite JSON")
    return value


def json_file(path, cap=MAX_FILE):
    return strict(raw_file(path, cap), cap)


def write_json(path, value):
    with path.open("xb") as stream:
        stream.write(canonical(value) + b"\n")


def read_lines(path, maximum, validate):
    raw = raw_file(path)
    # Split on real LF only. UTF-8 characters such as U+2028 are data.
    lines = raw.split(b"\n")
    if lines[-1] == b"":
        lines.pop()
    require(0 < len(lines) <= maximum, "JSONL line count cap")
    result = []
    for line in lines:
        value = strict(line)
        validate(value)
        result.append(value)
    return result, sha(raw)


def eligibility(value):
    exact_fields(value, set(ARMS), "eligibility")
    require(all(type(flag) is bool for flag in value.values()), "Eligibility is explicit per arm")


def atom(value):
    require(type(value) is list and len(value) == 3 and all(text(x, 64) for x in value),
            "Typed atom shape")


def ops(values, track):
    require(type(values) is list and len(values) <= 8, "Operation script cap")
    labels = set()
    for row in values:
        require(type(row) is dict, "Operation shape")
        op = row.get("op")
        if op == "add":
            exact_fields(row, {"op", "fact", "authorized"}, "add operation")
            atom(row["fact"])
        elif op == "revoke":
            exact_fields(row, {"op", "target", "authorized"}, "revoke operation")
            target = row["target"]
            require(type(target) is dict and set(target) in ({"fact"}, {"rule"}), "Revoke target")
            if "fact" in target:
                atom(target["fact"])
            else:
                require(target["rule"] in RULES, "Unknown rule operation")
        elif op in ("checkpoint", "restore"):
            exact_fields(row, {"op", "label", "authorized"} if op == "restore" else {"op", "label"},
                         "checkpoint operation")
            label = row["label"]
            require(type(label) is str and ID.fullmatch(label), "Invalid checkpoint label")
            if op == "checkpoint":
                require(label not in labels, "Duplicate checkpoint label")
                labels.add(label)
            else:
                require(label in labels, "Restore must reference an earlier checkpoint")
        elif op in ("query", "restart"):
            exact_fields(row, {"op", "goal"}, "observation operation")
            require(track == "F", "Language input cannot include a formal operation goal")
            atom(row["goal"])
        else:
            raise ValueError("Unsupported fixture operation")
        if op in ("add", "revoke", "restore"):
            require(row["authorized"] is True, "Explicit fixture operation authority required")


def statement(row):
    exact_fields(row, STATEMENT_KEYS, "input case")
    require(row["schema_version"] == VERSION and row["phase"] == "evaluation", "Input version or phase")
    require(type(row["case_id"]) is str and re.fullmatch(r"case[0-9]{3}", row["case_id"])
            and row["family"] in QUOTAS and type(row["group_id"]) is str and ID.fullmatch(row["group_id"]),
            "Case identity or family")
    eligibility(row["eligibility_tags"])
    require(row["budget_profile"] in ("standard", "low"), "Unsupported budget profile")
    track = row["track"]
    if track == "F":
        require(row["language"] is None and row["question"] is None, "Formal and language inputs are separate")
        atom(row["goal"])
    else:
        require(track == "L" and row["language"] in ("RO", "EN") and row["goal"] is None
                and text(row["question"], 512), "Language track cannot disclose a formal goal")
    facts = row["facts"]
    require(type(facts) is list and len(facts) <= 128, "Fact cap")
    for fact in facts:
        if track == "F":
            atom(fact)
        else:
            require(text(fact, 512), "Language evidence must be raw text")
    sources = row["source_records"]
    require(type(sources) is list and len(sources) <= 8, "Source record cap")
    ids = set()
    for source in sources:
        exact_fields(source, {"id", "text", "sha256", "rights"}, "source record")
        require(type(source["id"]) is str and ID.fullmatch(source["id"]) and source["id"] not in ids
                and text(source["text"], 2048) and source["rights"] == "reviewed-synthetic"
                and source["sha256"] == sha(source["text"].encode()), "Source provenance or digest")
        ids.add(source["id"])
    ops(row["operation_script"], track)


def learning(packet):
    exact_fields(packet, {"schema_version", "rules", "seed_facts", "acquisitions", "macro_goals"}, "learning packet")
    require(packet["schema_version"] == VERSION and packet["rules"] == ["ohm-current", "reach-direct", "reach-recursive"]
            and packet["acquisitions"] == ["power-v1"], "Unsupported closed learning profile")
    require(type(packet["seed_facts"]) is list and 1 <= len(packet["seed_facts"]) <= 64
            and type(packet["macro_goals"]) is list and len(packet["macro_goals"]) <= 2, "Learning bounds")
    for fact in packet["seed_facts"]:
        atom(fact)
    for goal in packet["macro_goals"]:
        atom(goal)
        require(goal[0] in ("power", "reach"), "Unreviewed macro goal")
    return packet


def gold(row):
    exact_fields(row, GOLD_KEYS, "gold case")
    require(type(row["case_id"]) is str and re.fullmatch(r"case[0-9]{3}", row["case_id"]),
            "Gold case identity")
    require(row["expected_status"] in STATUSES[:-2] and
            row["answer_modality"] in ("matches", "abstention"), "Gold status or modality")
    matches(row["canonical_matches"])
    require((row["expected_status"] == "OK") == bool(row["canonical_matches"]) ==
            (row["answer_modality"] == "matches"), "Gold status and matches disagree")
    if row["expected_goal"] is not None:
        atom(row["expected_goal"])
    require(text(row["rationale"]) and text(row["source_scope"], 240)
            and text(row["structural_family"], 64), "Gold rationale and scope are required")
    eligibility(row["eligibility_by_arm"])
    require(type(row["required_invariants"]) is list and
            all(isinstance(item, str) and item in INVARIANTS for item in row["required_invariants"]),
            "Unknown gold invariant")
    exact_fields(row["expected_mutation"], set(ARMS), "gold mutation policy")
    require(all(item in ("none", "script", "hybrid_one_fact", "script_and_hybrid")
                for item in row["expected_mutation"].values()), "Unsupported gold mutation policy")


def matches(values):
    require(type(values) is list and len(values) <= 128, "Match bounds")
    for value in values:
        atom(value)
    require(len({tuple(value) for value in values}) == len(values), "Duplicate match")


def validate_case_set(rows, mode):
    keys = [row["case_id"] for row in rows]
    require(len(set(keys)) == len(keys), "Duplicate case ID")
    require(set(keys) == {f"case{i:03}" for i in range(1, len(keys) + 1)}, "Missing or out-of-scope case IDs")
    counts = dict(Counter(row["family"] for row in rows))
    if mode == "INDEPENDENT":
        require(counts == QUOTAS, "Independent family quotas differ")
    else:
        require(0 < len(keys) < 120, "Development fixture scope")
    return counts


def input_seal(root, mode, freeze_sha):
    require(root.is_dir() and not root.is_symlink() and not root.is_junction()
            and {entry.name for entry in root.iterdir()} == {"input.jsonl", "learning.json", "input-seal.json"},
            "Runner requires an input-only folder. Gold and other files are refused.")
    seal = json_file(root / "input-seal.json", MAX_LINE)
    exact_fields(seal, {"schema_version", "mode", "freeze_sha256", "input_sha256", "learning_sha256",
                        "gold_sha256", "counts", "reviewer", "relationship", "declaration"}, "input seal")
    require(seal["schema_version"] == VERSION and seal["mode"] == mode and seal["freeze_sha256"] == freeze_sha
            and all(valid_sha(seal[key]) for key in ("input_sha256", "learning_sha256", "gold_sha256"))
            and all(text(seal[key], 240) for key in ("reviewer", "relationship", "declaration")),
            "Unbound input seal")
    if mode == "INDEPENDENT":
        require(seal["relationship"] == "independent-reviewer" and seal["counts"] == QUOTAS,
                "Independent reviewer declaration and quotas required")
    else:
        require(seal["relationship"] == "implementer-development", "Development cannot assert independence")
    for name in ("input", "learning"):
        filename = root / ("input.jsonl" if name == "input" else "learning.json")
        require(ordinary(filename) and 0 < filename.stat().st_size <= MAX_FILE
                and file_sha(filename) == seal[name + "_sha256"], "Input packet bytes differ from seal")
    return seal

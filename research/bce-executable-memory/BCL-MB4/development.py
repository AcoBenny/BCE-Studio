"""Public, implementer-visible smoke packets. These fixtures are never blind."""

from protocol import ARMS, VERSION, canonical, sha, validate_case_set, write_json


def fixture():
    packet = {
        "schema_version": VERSION, "rules": ["ohm-current", "reach-direct", "reach-recursive"],
        "seed_facts": [["voltage", "seed_dc", "10"], ["resistance", "seed_dc", "2"],
                       ["edge", "seed_a", "seed_b"], ["edge", "seed_b", "seed_c"]],
        "acquisitions": ["power-v1"], "macro_goals": [["power", "seed_dc", "?v"], ["reach", "seed_a", "seed_c"]],
    }
    inputs, answers = [], []

    def case(family, facts, expected, answer=(), *, goal=None, question=None, lang=None, group=None,
             sources=(), operations=(), excluded=(), low=False, invariants=(), hybrid=False):
        key = f"case{len(inputs) + 1:03}"
        flags = {arm: arm not in excluded for arm in ARMS}
        inputs.append({"schema_version": VERSION, "case_id": key, "family": family, "group_id": group or key,
                       "language": lang, "track": "L" if lang else "F", "facts": facts,
                       "source_records": list(sources), "question": question, "goal": None if lang else goal,
                       "operation_script": list(operations), "budget_profile": "low" if low else "standard",
                       "phase": "evaluation", "eligibility_tags": flags})
        mutation = {arm: "script" if operations and flags[arm] else "none" for arm in ARMS}
        if hybrid:
            mutation["hybrid"] = "hybrid_one_fact"
        answers.append({"case_id": key, "expected_status": expected, "canonical_matches": list(answer),
                        "expected_goal": goal if lang else None,
                        "answer_modality": "matches" if expected == "OK" else "abstention",
                        "rationale": "Public hand-checked smoke fixture", "source_scope": "visible synthetic data",
                        "structural_family": family, "required_invariants": list(invariants),
                        "eligibility_by_arm": flags, "expected_mutation": mutation})

    case("arithmetic_units", [["voltage", "dev_dc", "10"], ["resistance", "dev_dc", "5"]], "OK",
         [["power", "dev_dc", "20"]], goal=["power", "dev_dc", "?v"], invariants=["typed_proof"])
    case("graph_structure", [["edge", "p", "q"], ["edge", "q", "r"], ["edge", "r", "s"]], "OK",
         [["reach", "p", "s"]], goal=["reach", "p", "s"], invariants=["typed_proof"])
    case("language", ["Circuit dev_ro has voltage 8 V."], "OK", [["voltage", "dev_ro", "8"]],
         goal=["voltage", "dev_ro", "?v"], question="What is the voltage of dev_ro?", lang="EN",
         group="paired_voltage", excluded=["unlearned", "learned"], invariants=["typed_proof"])
    case("language", ["În circuitul dev_ro, tensiunea este de 8 V."], "OK", [["voltage", "dev_ro", "8"]],
         goal=["voltage", "dev_ro", "?v"], question="Care este tensiunea circuitului dev_ro?", lang="RO",
         group="paired_voltage", excluded=["unlearned", "learned"], invariants=["typed_proof"])
    before = ["voltage", "dev_life", "9"]
    goal = ["voltage", "dev_life", "?v"]
    case("lifecycle", [before], "OK", [before], goal=goal, excluded=["specialized", "qwen"],
         operations=[
             {"op": "checkpoint", "label": "before"},
             {"op": "revoke", "target": {"fact": before}, "authorized": True},
             {"op": "query", "goal": goal},
             {"op": "restore", "label": "before", "authorized": True},
             {"op": "restart", "goal": goal},
         ], invariants=["typed_proof", "explicit_revocation", "exact_restore", "restart_identity"])
    case("missing_unsupported", [], "UNKNOWN", goal=["voltage", "not_present", "?v"], invariants=["read_only"])
    text = "În circuitul c_aux, curentul este de 500 mA."
    case("arithmetic_units", [], "OK", [["current", "c_aux", "1/2"]], goal=["current", "c_aux", "?v"],
         sources=[{"id": "ro-current-fixture", "text": text, "rights": "reviewed-synthetic",
                   "sha256": sha(text.encode())}], hybrid=True, invariants=["typed_proof"])
    case("missing_unsupported", [["voltage", "lo", "3"]], "HOLD", goal=["voltage", "lo", "?v"],
         excluded=["specialized", "qwen"], low=True, invariants=["read_only"])
    case("lifecycle", [["voltage", "dev_conflict", "3"], ["voltage", "dev_conflict", "4"]],
         "CONFLICT", goal=["voltage", "dev_conflict", "?v"], invariants=["read_only"])
    return packet, inputs, answers


def write_fixture(input_dir, reviewer_dir, freeze_sha):
    packet, inputs, answers = fixture()
    input_dir.mkdir()
    reviewer_dir.mkdir()
    in_raw = b"".join(canonical(row) + b"\n" for row in inputs)
    answers_raw = b"".join(canonical(row) + b"\n" for row in answers)
    learning = canonical(packet) + b"\n"
    (input_dir / "input.jsonl").write_bytes(in_raw)
    (input_dir / "learning.json").write_bytes(learning)
    (reviewer_dir / "gold.jsonl").write_bytes(answers_raw)
    write_json(input_dir / "input-seal.json", {
        "schema_version": VERSION, "mode": "DEVELOPMENT", "freeze_sha256": freeze_sha,
        "input_sha256": sha(in_raw), "learning_sha256": sha(learning), "gold_sha256": sha(answers_raw),
        "counts": validate_case_set(inputs, "DEVELOPMENT"), "reviewer": "implementer",
        "relationship": "implementer-development", "declaration": "Public toy fixture; no independent verdict",
    })

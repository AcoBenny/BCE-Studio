"""Input-only MB4 execution. Raw observations are sealed before external scoring."""

import argparse
import os
import random
import sys
import time
from pathlib import Path

from protocol import (ARMS, VERSION, canonical, file_sha, input_seal, json_file, learning, read_lines,
                      require, sha, statement, validate_case_set, write_json)
from adapters import (NATIVE, RULE_TEXT, NativeCase, S, outcome, shadow_state, specialized, train, translate)
from model import Model, mb2

HERE = Path(__file__).resolve().parent
ENGINE_SHA256 = "e705dd71898e18f2469b4b1479d35e385ab91e5fb2801660a71c2356633d6b10"
SEED = 12705
MAX_SECONDS = 7200


def order(count):
    base = list(ARMS)
    random.Random(SEED).shuffle(base)
    shift = count % len(base)
    return base[shift:] + base[:shift]


def should_skip(deadline, eligible):
    if time.monotonic() >= deadline:
        return "NOT_RUN", "Run elapsed budget"
    if not eligible:
        return "UNSUPPORTED", "Predeclared arm eligibility"
    return None


class Bench:
    def __init__(self, exe, scratch, model=None):
        self.exe, self.scratch, self.model = exe, scratch, model
        self.artifacts = scratch / "proofs"
        self.artifacts.mkdir()

    def artifact(self, value):
        raw = canonical(value) + b"\n"
        digest = sha(raw)
        path = self.artifacts / (digest + ".json")
        if path.exists():
            require(path.read_bytes() == raw, "Proof artifact hash collision")
        else:
            with path.open("xb") as stream:
                stream.write(raw)
        return digest

    def trial(self, packet, case, arm, deadline):
        started = time.monotonic()
        goal = case["goal"]
        row = {"schema_version": VERSION, "case_id": case["case_id"], "family": case["family"],
               "group_id": case["group_id"], "arm": arm, "track": case["track"], "phase": "first",
               "eligible": case["eligibility_tags"][arm], "before": None, "after": None, "operations": [],
               "source_receipts": [{"id": item["id"], "sha256": item["sha256"]} for item in case["source_records"]],
               "operation_script_sha256": sha(canonical(case["operation_script"])),
               "query_tokens": None, "query_model_calls": 0, "acquisition": None,
               "proof_artifact_sha256": None, "proof_nodes": None, "solver_work": None,
               "raw_sha256": None, "parsed_goal": goal, "timing_class": None,
               "query_ms": None, "memory": None, "model_receipt": None}
        skipped = should_skip(deadline, row["eligible"])
        if skipped:
            result = outcome(skipped[0], reason=skipped[1])
        else:
            try:
                result = self._trial(packet, case, arm, row)
            except (OSError, S.Hold):
                result = outcome("HOLD", reason="Local state/transport unavailable")
            except ValueError:
                result = outcome("REJECTED", reason="Frozen input, proof, or mutation guard refused")
        row.update(status=result["status"], parsed_answer=result["matches"] if result["status"] == "OK" else None,
                   verified=result["verified"], reason=result.get("reason"),
                   wall_ms=round((time.monotonic() - started) * 1000, 3))
        if not skipped:
            try:
                row["memory"] = {"method": "Windows GlobalMemoryStatusEx at case end, whole host", **mb2.memory()}
            except OSError:
                pass
        return {**row, "receipt_sha256": sha(canonical(row))}

    def _trial(self, packet, case, arm, row):
        goal, facts = case["goal"], case["facts"]
        if case["track"] == "L" and arm != "qwen":
            if arm in ("unlearned", "learned"):
                return outcome("UNSUPPORTED", reason="Native solver only supports formal input")
            translated = translate(case)
            if translated is None:
                return outcome("UNSUPPORTED", reason="Question or evidence outside the frozen parser")
            goal, facts = translated
            row["parsed_goal"] = goal
        if arm in NATIVE:
            if not goal or goal[0] not in S.SC:
                return outcome("UNSUPPORTED", reason="Native predicate outside the frozen schema")
            actor = NativeCase(self, arm, case, goal, facts)
            row["timing_class"] = "native fresh engine process per query"
            row["query_tokens"] = {"prompt": 0, "output": 0}
            try:
                row["before"] = actor.snapshot()
                for step in case["operation_script"]:
                    row["operations"].append(actor.operation(step))
                result = actor.query()
                row["query_ms"] = actor.query_ms
                row["proof_artifact_sha256"] = actor.artifact(result, goal)
                row["proof_nodes"] = len(result["proof"]) if result.get("proof") is not None else None
                row["solver_work"] = result.get("work")
                return result
            finally:
                try:
                    row["after"] = actor.snapshot()
                    row["acquisition"] = actor.acquisition
                    if actor.acquisition["calls"] and self.model is not None:
                        row["model_receipt"] = self.model.last
                        row["raw_sha256"] = (self.model.last or {}).get("raw_sha256")
                finally:
                    actor.close()
        if arm == "specialized":
            for atom in facts:
                S.clean_fact(atom)
            active, rules, steps, before, after = shadow_state(case, packet, facts, use_query=True)
            row.update(before=before, after=after, operations=steps,
                       timing_class="specialized in-process", query_tokens={"prompt": 0, "output": 0})
            query_started = time.monotonic()
            result = specialized(active, rules, goal, case["budget_profile"] == "low")
            row["query_ms"] = (time.monotonic() - query_started) * 1000
            return result
        if case["budget_profile"] == "low":
            return outcome("UNSUPPORTED", reason="No equal native work-unit budget")
        if self.model is None:
            return outcome("NOT_RUN", reason="Pinned local CPU model unavailable")
        if case["track"] == "F":
            active, rules, steps, before, after = shadow_state(case, packet, facts, use_query=False)
            row.update(before=before, after=after, operations=steps)
        else:
            active, rules = facts, set(packet["rules"]) | set(packet["acquisitions"])
            identity = sha(canonical(active))
            row.update(before={"active_sha256": identity}, after={"active_sha256": identity})
        # Freeze the input boundary: neither expected fields nor scorer
        # objects can cross it, and language contexts have no formal goal.
        context = {"active_premises": active, "known_rules": [RULE_TEXT[key] for key in sorted(rules)],
                   "source_records": [item["text"] for item in case["source_records"]],
                   "ordered_updates": case["operation_script"]}
        if case["track"] == "L":
            context.update(question=case["question"], common_premises=packet["seed_facts"])
        else:
            context["goal"] = goal
        result, receipt = self.model.standalone(context)
        row.update(query_model_calls=receipt["calls"], query_tokens=receipt["tokens"],
                   raw_sha256=receipt.get("raw_sha256"), timing_class=receipt.get("residency_before"),
                   model_receipt=receipt, query_ms=receipt.get("ms"))
        return result


def run(exe, packet_dir, scratch, *, freeze_sha, mode, ollama=None, cache=None, seconds=MAX_SECONDS):
    require(os.name == "nt" and file_sha(exe) == ENGINE_SHA256, "Exact qualified Windows engine required")
    require(type(seconds) is int and 1 <= seconds <= MAX_SECONDS, "Run wall budget")
    installed = Path.home() / "AppData" / "Local" / "BCEStudio"
    require(not scratch.is_relative_to(installed.resolve()) and not scratch.is_relative_to(packet_dir)
            and not packet_dir.is_relative_to(scratch) and Path.cwd().resolve() != packet_dir,
            "Use independent scratch, runner working directory and input directory")
    seal = input_seal(packet_dir, mode, freeze_sha)
    scratch.mkdir()
    (scratch / "cases").mkdir()
    trained = scratch / "trained"
    trained.mkdir()
    started = time.monotonic()
    deadline = started + seconds
    packet = learning(json_file(packet_dir / "learning.json", 65536))
    require(file_sha(packet_dir / "learning.json") == seal["learning_sha256"], "Learning bytes changed")
    training = train(exe, trained, packet)
    # First semantic access to evaluation inputs occurs after all learned
    # states are closed. Before this point only the bytes were hashed.
    cases, input_sha = read_lines(packet_dir / "input.jsonl", 120, statement)
    require(input_sha == seal["input_sha256"] and validate_case_set(cases, mode) == seal["counts"],
            "Case bytes or family counts differ from seal")
    model, unavailable = None, None
    if ollama is not None and cache is not None and time.monotonic() < deadline:
        try:
            model = Model(ollama, cache, scratch / "model", deadline).__enter__()
        except (ValueError, OSError, RuntimeError, KeyError) as err:
            unavailable = type(err).__name__
    bench = Bench(exe, scratch, model)
    row_file = scratch / "rows.jsonl"
    try:
        with row_file.open("xb") as stream:
            for index, case in enumerate(cases):
                for arm in order(index):
                    stream.write(canonical(bench.trial(packet, case, arm, deadline)) + b"\n")
                    stream.flush()
    finally:
        if model is not None:
            model.close()
    receipt = {"schema_version": VERSION, "mode": mode, "case_count": len(cases), "row_count": len(cases) * 5,
               "freeze_sha256": freeze_sha, "input_sha256": input_sha,
               "gold_sha256": seal["gold_sha256"], "learning_sha256": seal["learning_sha256"],
               "reviewer": seal["reviewer"], "relationship": seal["relationship"], "declaration": seal["declaration"],
               "rows_sha256": file_sha(row_file), "family_counts": seal["counts"], "seed": SEED,
               "elapsed_ms": round((time.monotonic() - started) * 1000, 3),
               "engine_sha256": ENGINE_SHA256, "candidate": "435db2dc3c167d85fc8a89e52cc044a6ef0fe296",
               "model_preflight": model.preflight if model else None, "model_unavailable": unavailable,
               "model_calls": model.calls if model else {"qwen": 0, "hybrid": 0}, "training": training}
    write_json(scratch / "run-seal.json", receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--mode", choices=("DEVELOPMENT", "INDEPENDENT"), default="DEVELOPMENT")
    parser.add_argument("--ollama", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--wall-seconds", type=int, default=MAX_SECONDS)
    args = parser.parse_args()
    from freeze import validate_freeze
    freeze_sha = validate_freeze(HERE)
    receipt = run(args.exe.resolve(), args.input.resolve(), args.work.resolve(), freeze_sha=freeze_sha,
                  mode=args.mode, ollama=args.ollama, cache=args.cache, seconds=args.wall_seconds)
    print(canonical({key: value for key, value in receipt.items() if key != "reviewer"}).decode(), flush=True)


if __name__ == "__main__":
    main()

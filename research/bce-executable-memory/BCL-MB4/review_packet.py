"""Reviewer-side input and gold validation, before transfer of input-only bytes."""

import argparse
from pathlib import Path

from freeze import require_committed_freeze, validate_freeze
from protocol import (VERSION, file_sha, gold, learning, raw_file, read_lines, require, sha,
                      statement, strict, text, validate_case_set, write_json)


def seal(input_path, learning_path, gold_path, destination, freeze_sha, reviewer, declaration):
    require(text(reviewer, 240) and text(declaration, 240), "Reviewer identity and relationship declaration required")
    cases, input_sha = read_lines(input_path, 120, statement)
    ratings, gold_sha = read_lines(gold_path, 120, gold)
    counts = validate_case_set(cases, "INDEPENDENT")
    learning_bytes = raw_file(learning_path, 65536)
    learning_record = learning(strict(learning_bytes))
    gold_by_id = {row["case_id"]: row for row in ratings}
    require(len(ratings) == len(gold_by_id) == 120 and
            {row["case_id"] for row in cases} == set(gold_by_id), "Identical unique input and gold IDs required")
    training_ids = {row[1] for row in learning_record["seed_facts"]}
    training_ids |= {row[2] for row in learning_record["seed_facts"] if row[0] in ("edge", "reach")}
    for row in cases:
        expected = gold_by_id[row["case_id"]]
        require(row["eligibility_tags"] == expected["eligibility_by_arm"], "Eligibility differs between case and gold")
        require((row["track"] == "L") == (expected["expected_goal"] is not None), "Gold track shape")
        if row["track"] == "F":
            entities = {atom[1] for atom in [row["goal"], *row["facts"]]}
            entities |= {atom[2] for atom in [row["goal"], *row["facts"]] if atom[0] in ("edge", "reach")}
            require(not (entities & training_ids), "Formal training/evaluation entity overlap")
    input_bytes = raw_file(input_path)
    require(sha(input_bytes) == input_sha and file_sha(gold_path) == gold_sha,
            "Source bytes changed during reviewer handoff")
    destination.mkdir()
    (destination / "input.jsonl").write_bytes(input_bytes)
    (destination / "learning.json").write_bytes(learning_bytes)
    write_json(destination / "input-seal.json", {
        "schema_version": VERSION, "mode": "INDEPENDENT", "freeze_sha256": freeze_sha,
        "input_sha256": input_sha, "learning_sha256": sha(learning_bytes), "gold_sha256": gold_sha,
        "counts": counts, "reviewer": reviewer, "relationship": "independent-reviewer",
        "declaration": declaration,
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("cases", "learning", "gold", "out"):
        parser.add_argument("--" + arg, required=True, type=Path)
    parser.add_argument("--published-commit", required=True)
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--declaration", required=True)
    args = parser.parse_args()
    require_committed_freeze(args.published_commit)
    seal(args.cases, args.learning, args.gold, args.out, validate_freeze(),
         args.reviewer, args.declaration)


if __name__ == "__main__":
    main()

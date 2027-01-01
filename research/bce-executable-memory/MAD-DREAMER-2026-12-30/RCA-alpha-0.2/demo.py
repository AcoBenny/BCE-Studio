"""Reproducible deterministic controller comparison; not a model benchmark."""
import json
from adaptive import AdaptiveController, make_contract, digest, _legacy

EXPECTED = {"a": 2, "b": 4, "c": 6}


def oracle(issue, receipt):
    def grade(candidate):
        passed = sorted(k for k, v in EXPECTED.items() if candidate.get(k) == v)
        return {"verifier_id": "arithmetic-fixture", "issue": issue,
                "candidate_digest": digest(candidate), "verified": True,
                "score": len(passed), "passed": passed, "refs": [receipt],
                "resolved": issue in passed}
    return grade


def compare():
    baseline = {"a": 0, "b": 0, "c": 0}
    steps = [
        ("a", "initial", 1), ("b", "initial", 1), ("c", "initial", 6),
        ("a", "corrected", 2), ("b", "corrected", 4),
    ]
    old = _legacy.Governor(5)
    old.best = (0, baseline.copy())
    old_trace = []
    for issue, strategy, value in steps:
        if old.stop:
            break
        candidate = {**old.best[1], issue: value}
        proof = oracle(issue, f"legacy-{issue}-{strategy}")(candidate)
        gain = old.finish(old.reserve(f"{issue}-{strategy}"), candidate,
                          proof["score"], lambda c, s: oracle(issue, "check")(c)["score"] == s)
        old_trace.append({"issue": issue, "accepted": gain, "spent": old.spent})
    new = AdaptiveController(make_contract("synthetic-demo", "fixture-0.2", "arithmetic-fixture",
                                          {k: [] for k in EXPECTED}, mode="AUTO", auto_cap=5))
    new.baseline(baseline, oracle("baseline", "baseline-proof"))
    trace = []
    for issue, strategy, value in steps:
        if strategy != "initial":
            new.reconsider(issue, strategy, [f"{issue}:new-distinct-fixture-observation"])
        candidate = {**new.best["candidate"], issue: value}
        gain = new.finish(new.reserve(issue, strategy), candidate, oracle(issue, f"alpha-{issue}-{strategy}"))
        trace.append({"issue": issue, "accepted": gain, "spent": new.spent,
                      "passed": new.best["proof"]["passed"], "next": new.decision()["status"]})
    return {"scope": "deterministic arithmetic fixture, no model invocation", "baseline": baseline,
            "legacy": {"spent": old.spent, "stop": old.stop, "best_score": old.best[0],
                       "trace": old_trace},
            "alpha": {"spent": new.spent, "stop": new.decision()["status"],
                      "best_score": new.best["proof"]["score"], "trace": trace},
            "limits": "scenario deliberately includes two failed attempts plus an independent mandatory issue; not representative of LLM task accuracy"}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, sort_keys=True))

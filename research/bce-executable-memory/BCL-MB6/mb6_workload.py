"""Predeclared synthetic MB6 training, evaluation and repeated-query workload."""

from collections import deque
from fractions import Fraction

from mb6_native import Lab, RESEARCH, initialize

from transfer import seed

RULES = ("ohm-current", "electrical-power", "reach-direct", "reach-recursive")
ROUNDS = 3
PER_GOAL = 800
REUSES = 120


def graph_oracle(edges, origin, destination):
    seen = set()
    queue = deque(right for left, right in edges if left == origin)
    while queue:
        node = queue.popleft()
        if node not in seen:
            seen.add(node)
            queue.extend(right for left, right in edges if left == node)
    return sorted(seen) if destination == "?v" else [destination] if destination in seen else []


def workloads():
    facts, training, holdout = [], [], []

    def arithmetic(target, collection, label, predicate, voltage, resistance=None, current=None, power=None):
        prefix = f"mb6_{label}"
        values = {"voltage": voltage, "resistance": resistance, "current": current, "power": power}
        facts.extend([key, prefix, str(value)] for key, value in values.items() if value is not None)
        if voltage is not None and resistance is not None and current is None:
            values["current"] = Fraction(voltage, resistance)
        if voltage is not None and values["current"] is not None and power is None:
            values["power"] = voltage * Fraction(values["current"])
        goal = [predicate, prefix, "?v"]
        matches = [[predicate, prefix, str(values[predicate])]] if values[predicate] is not None else []
        collection.append({"id": label, "family": "arithmetic", "goal": goal, "matches": matches,
                           "status": "OK" if matches else "UNKNOWN", "shape": target})

    def graph(collection, label, topology, destination, origin="a"):
        prefix = f"mb6_{label}"
        edges = [tuple(link) for link in topology.split()]
        facts.extend(["edge", prefix + left, prefix + right] for left, right in edges)
        ends = graph_oracle(edges, origin, destination)
        goal = ["reach", prefix + origin, "?v" if destination == "?v" else prefix + destination]
        matches = [["reach", prefix + origin, prefix + end] for end in ends]
        collection.append({"id": label, "family": "graph", "goal": goal, "matches": matches,
                           "status": "OK" if matches else "UNKNOWN",
                           "shape": [topology, origin, destination == "?v"]})

    arithmetic("explicit I,V power", training, "tr_a1", "power", 7, current=3)
    arithmetic("explicit stored power", training, "tr_a2", "power", None, power=13)
    arithmetic("stored current alone", training, "tr_a3", "current", None, current=4)
    graph(training, "tr_g1", "ab", "b")
    graph(training, "tr_g2", "ac", "?v")
    graph(training, "tr_g3", "ab de", "e")
    graph(training, "tr_g4", "ab ac", "?v")
    graph(training, "tr_g5", "ab cb", "c")
    graph(training, "tr_g6", "ac ed", "?v")

    arithmetic("derive power from U,R", holdout, "e_a1", "power", 13, resistance=6)
    arithmetic("negative U guarded current", holdout, "e_a2", "current", -15, resistance=8)
    arithmetic("zero U guarded power", holdout, "e_a3", "power", 0, resistance=9)
    arithmetic("V present but R/I missing", holdout, "e_a4", "power", 11)
    arithmetic("R present but U missing", holdout, "e_a5", "current", None, resistance=17)
    arithmetic("direct signed V with R", holdout, "e_a6", "voltage", -5, resistance=7)
    graph(holdout, "e_g1", "ab bc cd", "?v")
    graph(holdout, "e_g2", "ab ac bd ce", "e")
    graph(holdout, "e_g3", "ab bc ca cd", "?v")
    graph(holdout, "e_g4", "ab ba de ef", "f")
    graph(holdout, "e_g5", "ab ac bd cd de ec", "d")
    graph(holdout, "e_g6", "ba cb dc", "?v", origin="b")
    return facts, training, holdout


def make_lab(path, exe, facts):
    seeded = [["voltage", "mb6_witness", "17"], ["resistance", "mb6_witness", "9"],
              ["edge", "mb6_start", "mb6_middle"], ["edge", "mb6_middle", "mb6_end"]]
    with Lab(initialize(path), exe) as lab:
        seed(lab, seeded, RULES)
        for offset in range(0, len(facts), 24):
            seed(lab, facts[offset:offset + 24])
    return path


def repeated(holdout):
    # First a wildcard query, then a different ground query whose proof can be subsumed.
    ground = {"id": "subsumed", "family": "graph", "goal": ["reach", "mb6_e_g1a", "mb6_e_g1d"],
              "status": "OK", "matches": [["reach", "mb6_e_g1a", "mb6_e_g1d"]]}
    missing = {"id": "subsumed_missing", "family": "graph", "goal": ["reach", "mb6_e_g1a", "mb6_e_g1z"],
               "status": "UNKNOWN", "matches": []}
    repeat_indices = (0, 2, 6, 8, 3, 9)
    return [*holdout, ground, missing, *(holdout[i] for i in repeat_indices)]

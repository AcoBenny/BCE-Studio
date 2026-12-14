"""Observation-only typed learning and bounded one-symbol composition for COG-002.
All outputs provisional; native proof/admission remains the existing BCE boundary.
"""
import hashlib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

import dag_worker as W
import dag_r2_search as G
import dag_r1_library as L
import structural as R

POLICY = 'cog002-observation-symbol-v1'
CAP = 100000
MAX_MESSAGE = 131072
ENGINE = 'ad91342a74b87eda0cc9df2a3be487fee9cb6ab3880238b29513288a3a8feea6'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sources():
    """Bind exactly the source sections used here, allowing a minimal offline copy.
    Full dependency Git blob pins are separately recorded in the release evidence.
    """
    def raw(m):
        return Path(m.__file__).read_bytes()
    w = raw(W).split(b'class Budget', 1)[0]
    l = raw(L).split(b'def fit(', 1)[0]
    r = raw(R)
    if b'def observations(' in r:
        r = r.split(b'def observations(', 1)[0] + r[r.index(b'def persist('):r.index(b'def restore_catalog(')]
    return {n: hashlib.sha256(b).hexdigest() for n, b in
            [('learner', Path(__file__).read_bytes()), ('typed_core', w),
             ('goal_generator', raw(G)), ('pattern_core', l), ('memory_core', r)]}


def binding(engine_sha):
    need(engine_sha == ENGINE, 'retained COG-001 engine identity required')
    return {'policy': POLICY, 'engine_sha256': engine_sha,
            'source_sections_sha256': sources(), 'native_status': 'NOT_RUN'}


def observations(req):
    need(type(req) is dict and set(req) == {'types', 'out', 'observations'}, 'observation request fields')
    types, out, rows = req['types'], req['out'], req['observations']
    need(type(types) is list and 2 <= len(types) <= W.CAPS['input_count']
         and all(type(t) is str and t in W.DIM for t in types)
         and type(out) is str and out in W.DIM, 'typed request')
    need(type(rows) is list and 2 <= len(rows) <= W.CAPS['labels'], 'label cap')
    seen = {}
    for row in rows:
        need(type(row) is dict and set(row) == {'x', 'y'} and type(row['x']) is list
             and len(row['x']) == len(types), 'observation shape')
        need(all(W.parse(v, t)[0] == 'OK' for v, t in zip(row['x'], types, strict=True))
             and W.parse(row['y'], out)[0] == 'OK', 'invalid training observation')
        x = tuple(row['x'])
        need(x not in seen or seen[x] == row['y'], 'conflicting observations')
        seen[x] = row['y']
    need(len(seen) == len(rows), 'duplicate observations')
    return types, out, rows


class Limit(Exception):
    pass


class Search:
    def __init__(self, types):
        self.types = types
        self.started = time.perf_counter()
        self.cpu = time.process_time()
        self.counts = Counter()
        self.cache = {}
        self.leaves = [(t, 'input', i) for i, t in enumerate(types)]
        self.universe = set(self.leaves)
        self.goal = G.Goal(types, self.charge, self.add_terms, self.val)

    def charge(self, k):
        if self.counts['work'] >= CAP or time.perf_counter() - self.started > 9:
            raise Limit('work_or_wall')
        if k == 'evaluation' and self.counts[k] >= W.CAPS['evaluations']:
            raise Limit('evaluations')
        self.counts[k] += 1
        self.counts['work'] += 1

    def add_terms(self, terms):
        for e in terms:
            self.charge('closure')
            W.validate(e, self.types)
            self.universe.update(W.nodes(e))
            self.universe.add(e)
            if len(self.universe) > W.CAPS['candidates']:
                raise Limit('candidates')

    def val(self, e, x):
        k = (e, tuple(x))
        self.charge('lookup')
        if k not in self.cache:
            self.charge('evaluation')
            self.cache[k] = W.parse(x[e[2]], e[0]) if e[1] == 'input' else W.operate(
                e[0], e[1], self.val(e[2], x), self.val(e[3], x))
        return self.cache[k]

    def consistent(self, e, rows):
        return W.leaf_nodes(e) == set(self.leaves) and all(
            W.rendered(self.val(e, row['x'])) == row['y'] for row in rows)

    def receipt(self):
        return {'counts': dict(self.counts), 'unique_terms': len(self.universe), 'work_cap': CAP,
                'wall_ms': (time.perf_counter() - self.started) * 1000,
                'cpu_ms': (time.process_time() - self.cpu) * 1000}


def answer(req, s, status, candidate=None, **extra):
    return {'policy': POLICY, 'request_sha256': R.identity(req), 'status': status,
            'authority': False, 'native_verified': False, 'candidate': candidate,
            **extra, 'cost': s.receipt()}


def induce(req):
    types, out, rows = observations(req)
    s = Search(types)
    strata = []
    try:
        for n in range(W.CAPS['distinct_ops'] + 1):
            candidates = s.goal.root(out, n, rows, False)
            survivors = [e for e in candidates if s.consistent(e, rows)]
            strata.append({'distinct_ops': n, 'candidates': len(candidates), 'survivors': len(survivors)})
            if survivors:
                return answer(req, s, 'PROVISIONAL_MINIMAL' if len(survivors) == 1 else 'AMBIGUOUS',
                              survivors[0] if len(survivors) == 1 else None,
                              complete_minimal_stratum=True, strata=strata)
        return answer(req, s, 'HOLD_NO_HYPOTHESIS', complete_minimal_stratum=False, strata=strata)
    except (Limit, OverflowError) as exc:
        return answer(req, s, 'HOLD_BUDGET', reason=str(exc), complete_minimal_stratum=False, strata=strata)


def load_symbol(folder, symbol_id, bound):
    need(type(symbol_id) is str and re.fullmatch('[a-f0-9]{64}', symbol_id), 'symbol id')
    record = R.read_catalog(Path(folder) / (symbol_id + '.json'), bound)
    need(R.identity(record) == symbol_id and record['kind'] == 'observation-symbol'
         and record['native_verified'] is False, 'derived symbol binding')
    types, out, rows = observations(record['training'])
    e = W.tup(record['expression']); W.validate(e, types)
    need(e[0] == out and W.leaf_nodes(e) == {(t, 'input', i) for i, t in enumerate(types)}
         and all(W.rendered(W.evaluate(e, row['x'])) == row['y'] for row in rows)
         and W.tup(record['body']) == L.literal(e), 'symbol reconstruction')
    return record


def compose(req, record, symbol_id):
    types, out, rows = observations(req)
    s = Search(types)
    # The recalled expression is a typed callable, not a new grammar operator.
    # All expansions retain full primitive cost and guards; one proper wrapper only.
    try:
        pattern = W.tup(record['body'])
        proposals = set()
        for macro in L.expand(pattern, s.leaves, True):
            s.charge('macro_expansion')
            W.validate(macro, types)
            for leaf in s.leaves:
                for a, b in ((macro, leaf), (leaf, macro)):
                    for op in W.OPS:
                        s.charge('wrapper_probe')
                        if out not in W.legal_outputs(a[0], b[0], op):
                            continue
                        e = W.node(out, op, a, b)
                        if len(W.nodes(e)) > W.CAPS['distinct_ops'] or W.unfolded(e) > W.CAPS['unfolded_ops']:
                            continue
                        if W.leaf_nodes(e) != set(s.leaves):
                            continue
                        proposals.add(e)
                        if len(proposals) > W.CAPS['candidates']:
                            raise Limit('candidates')
        s.add_terms(sorted(proposals))
        survivors = [e for e in sorted(proposals) if s.consistent(e, rows)]
        unique = len(survivors) == 1
        return answer(req, s, 'PROVISIONAL_GUIDED' if unique else 'HOLD_GUIDED_AMBIGUITY',
                      survivors[0] if unique else None, complete_minimal_stratum=False,
                      scoped_candidates=len(proposals), scoped_survivors=len(survivors),
                      symbol_used=symbol_id if unique else None,
                      expanded_distinct_ops=len(W.nodes(survivors[0])) if unique else None)
    except (Limit, OverflowError) as exc:
        return answer(req, s, 'HOLD_BUDGET', reason=str(exc), complete_minimal_stratum=False, symbol_used=None)


def main():
    raw = sys.stdin.buffer.read(MAX_MESSAGE + 1)
    need(len(raw) <= MAX_MESSAGE, 'message cap')
    packet = json.loads(raw)
    if packet.get('op') == 'induce':
        need(set(packet) == {'op', 'request'}, 'induce fields')
        result = induce(packet['request'])
    elif packet.get('op') == 'compose':
        need(set(packet) == {'op', 'request', 'folder', 'symbol_id', 'engine_sha256'}, 'compose fields')
        b = binding(packet['engine_sha256'])
        record = load_symbol(packet['folder'], packet['symbol_id'], b)
        result = compose(packet['request'], record, packet['symbol_id'])
    else:
        raise ValueError('unsupported operation')
    encoded = R.canonical(result)
    need(len(encoded) <= MAX_MESSAGE, 'response cap')
    sys.stdout.buffer.write(encoded + b'\n')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({'status': 'HOLD', 'authority': False, 'native_verified': False,
                          'candidate': None, 'reason': str(exc)[:240]}))
        raise SystemExit(2)

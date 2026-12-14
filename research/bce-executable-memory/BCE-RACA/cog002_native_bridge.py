"""COG-002: route an observation-derived symbol to an existing native proof plan.
No rule insertion, native build, model call, or canonical memory mutation.
The CLI fixture is a separate, explicitly synthetic lab, never a learner writer.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack

HERE = Path(__file__).resolve().parent
ENGINE = 'ad91342a74b87eda0cc9df2a3be487fee9cb6ab3880238b29513288a3a8feea6'
EVIDENCE = 'ee380a527ddb1ff46d778077d7f4b903a2a1fadaaf235cf18519a01ee8537988'
SYMBOL = '125c37671eb448df19519dba705e32b385a160869d098f074aa3522603bcbdc9'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def source_expression(graph, roles, schema):
    import dag_worker as W
    need(type(roles) is list and 2 <= len(roles) <= 4 and len(set(roles)) == len(roles), 'role binding')
    need(all(p in schema and schema[p][0] == 'obj' and schema[p][1] in W.DIM for p in roles), 'role type')
    types = [schema[p][1] for p in roles]
    def walk(i):
        n = graph['nodes'][i]
        if n['op'] == 'input':
            p = graph['roles'][str(i)]
            need(p in roles and n['type'] == schema[p][1], 'source role mismatch')
            return (n['type'], 'input', roles.index(p))
        return W.node(n['type'], n['op'], walk(n['args'][0]), walk(n['args'][1]))
    e = walk(graph['root'])
    W.validate(e, types)
    need(W.leaf_nodes(e) == {(t, 'input', i) for i, t in enumerate(types)}, 'unused source role')
    return e


def recall(folder, evidence_path):
    import cog002_learning as C
    import dag_worker as W
    import dag_r1_library as L
    import structural as R
    need(sha(evidence_path) == EVIDENCE, 'frozen portable receipt changed')
    result = json.loads(Path(evidence_path).read_bytes())
    need(result['symbol_id'] == SYMBOL and result['native'] == 'NOT_RUN', 'portable receipt scope')
    record = C.load_symbol(folder, SYMBOL, C.binding(ENGINE))
    t, packet = result['transfer'], result['converter_packet']
    types, out, observations = C.observations(result['transfer_request'])
    need(record == result['record'] and R.identity(result['train']) == record['training_receipt_sha256'], 'training receipt mismatch')
    need(t['authority'] is False and t['native_verified'] is False and t['status'] == 'PROVISIONAL_GUIDED'
         and t['symbol_used'] == SYMBOL and t['request_sha256'] == R.identity(result['transfer_request'])
         and packet['evidence_ref'] == R.identity(t) and packet['symbol_ref'] == SYMBOL
         and packet['expanded_expression'] == t['candidate'] and packet['types'] == types and packet['out'] == out,
         'unbound transfer receipt')
    candidate = W.tup(t['candidate']); W.validate(candidate, types)
    need(candidate[0] == out and W.leaf_nodes(candidate) == {(v, 'input', i) for i, v in enumerate(types)}
         and all(W.rendered(W.evaluate(candidate, row['x'])) == row['y'] for row in observations)
         and any(L.match(W.tup(record['body']), n, True) is not None for n in W.nodes(candidate) if n != candidate),
         'unbound composition')
    return {'candidate': candidate, 'types': types, 'out': out, 'symbol_ref': SYMBOL,
            'proposal_ref': R.identity(t), 'authority': False, 'native_verified': False}


def route(lab, proposal, root, roles, entities, plan_folder, link_id=None):
    """Trusted Main Brain caller only: proposal comes from recall, not model output.
    Exact source match and all native proof checks are mandatory on each use.
    """
    import abstraction as A
    import cognitive_frames as F
    import cognitive_port as P
    import dag_worker as W
    import executable_catalog as E
    import qualify_native as Q
    import structural as R
    from coordinator import valid_goal
    start = time.perf_counter()
    need(Q.file_sha(lab.native_exe) == ENGINE, 'exact COG-001 engine')
    # The existing revision and engine verifier remain the authority boundary.
    snap, db, manifest, cells = Q.binding(lab)
    need(snap['engine_sha256'] == ENGINE, 'scoped engine binding')
    graph = A.extract(root, cells, Q.S.SC)
    expression = source_expression(graph, roles, Q.S.SC)
    need(proposal['authority'] is False and proposal['native_verified'] is False
         and expression == proposal['candidate'] and expression[0] == proposal['out']
         and [Q.S.SC[p][1] for p in roles] == proposal['types'], 'HOLD_SOURCE_MISMATCH')
    need(all(manifest['sources'].get(cid) for cid in graph['rule_ids']), 'source provenance')
    folder = P.local_folder(plan_folder, lab)
    binding = {**snap, 'engine_sha256': ENGINE, 'policy': P.PLAN_POLICY}
    lineage = {'origin': 'observation-guided-existing-source', 'observation_symbol': proposal['symbol_ref'],
               'proposal_sha256': proposal['proposal_ref'], 'source_graph_sha256': R.identity(graph),
               'role_binding': roles}
    previous = None
    if link_id is not None:
        need(type(link_id) is str and re.fullmatch('[a-f0-9]{64}', link_id), 'plan link ID')
        previous = E.load(folder / (link_id + '.json'), binding)
        need(all(previous.get(k) == v for k, v in lineage.items()), 'stale or different learned link')
    need(type(entities) is list and 0 < len(entities) <= F.MAX_QUESTIONS, 'entity cap')
    goals = [[root, e, '?v'] for e in entities]
    need(all(valid_goal(g) for g in goals), 'typed goal')
    intent = {'status': 'READY', 'goals': goals, 'request_sha256': R.identity({'goals': goals, **lineage})}
    group = F.batch(intent)
    expected = []
    for goal in group['goals']:
        vals = []
        for p in roles:
            found = [b['atom'][2] for b in cells.values() if b['kind'] == 'fact' and b['atom'][:2] == [p, goal[1]]]
            need(len(found) == 1, 'HOLD_MISSING_OR_CONFLICTING_INPUT')
            vals.append(found[0])
        status, value = W.evaluate(expression, vals)
        need(status in ('OK', 'ZERO', 'GUARD'), 'HOLD_UNSUPPORTED_DOMAIN')
        expected.append((status, W.rendered((status, value))))
    need(any(s == 'OK' for s, _ in expected), 'no positive applicability witness')
    request = {'op': 'raca_plan_batch', 'goals': group['goals'], 'budget': group['total_budget'],
               'per_goal': group['per_goal'], 'mode': 'plan'}
    if previous is not None:
        request['expected'] = previous['descriptor']
    # One grouped native session; no replay, fallback or mutation by the learner.
    run, actual, sources, current_cells, _ = Q.session(lab, lab.native_exe, ENGINE, [request], snap)
    need(actual == snap and len(run['values']) == 1, 'snapshot or frame changed')
    env = run['values'][0]
    record = E.capture(binding, env)
    rules = {s['rule'] for s in env['descriptor']['steps'] if s['rule'] is not None}
    need(rules == set(graph['rule_ids']) and env['descriptor']['root'] == root, 'plan source mismatch')
    if previous is not None:
        need(previous['descriptor'] == record['descriptor'], 'plan recertification failed')
    rows = []
    for goal, raw, (status, value) in zip(group['goals'], env['results'], expected, strict=True):
        receipt = Q.receipt(goal, raw, group['per_goal'], binding, sources, current_cells)
        if status == 'OK':
            need(receipt['status'] == 'OK' and receipt['verified'] is True
                 and receipt['matches'] == [[root, goal[1], value]]
                 and rules <= {n['cell'] for n in raw['proof']}, 'HOLD_PREDICTION_OR_PROOF_MISMATCH')
        else:
            need(receipt['status'] == 'UNKNOWN' and receipt['verified'] is False
                 and not receipt['matches'] and not raw['proof'], 'HOLD_GUARD_DISAGREEMENT')
        need(type(receipt['charged_work']) is int, 'unknown native cost')
        rows.append({'receipt': receipt, 'proof': raw['proof']})
    work = env['compile_work'] + sum(r['receipt']['charged_work'] for r in rows)
    need(work == env['work'] and work <= group['total_budget'] and Q.binding(lab)[0] == snap, 'work or revision mismatch')
    packet, evidence = F.compact(intent, group, rows, binding)
    path = R.persist(folder, {**record, **lineage})
    need(previous is None or path.stem == link_id, 'recertified link changed')
    context = {'format': F.FORMAT, 'kind': 'source-verified-context', 'symbol_ref': proposal['symbol_ref'],
               'plan_ref': path.stem, 'proposal_ref': proposal['proposal_ref'], 'result_packet': packet,
               'scope': 'native results on this exact revision only; learned symbol is not rule authority'}
    return {'status': 'PASS_NATIVE_LINK', 'authority': False, 'context': context, 'evidence': evidence,
            'binding': binding, 'cost': {'native_sessions': 1, 'logical_goals': group['logical_goals'],
                'unique_goals': group['unique_goals'], 'native_work': work, 'compile_work': env['compile_work'],
                'snapshot_bytes': db.stat().st_size, 'context_bytes': len(F.canonical(context)),
                'evidence_bytes': len(F.canonical(evidence)), 'plan_bytes': path.stat().st_size,
                'wall_ms': (time.perf_counter()-start)*1000, 'model_calls': 0, 'model_tokens': None,
                'backend': 'native-cpu', 'peak_ram_bytes': None, 'vram_bytes': None}}


def demo(engine, work, *, route_fn=route):
    """Independently specified source fixture, not rules emitted by learner."""
    need(os.name == 'nt' and sha(engine) == ENGINE, 'exact Windows engine required')
    need(not work.exists() and work.parent.is_dir() and not work.is_relative_to(HERE.parent)
         and not work.is_relative_to((Path.home()/'AppData/Local/BCEStudio').resolve()), 'fresh disposable root required')
    import qualify_native as Q
    import coordinator
    import mb6_native
    import structural as R
    proposal = recall(HERE/'evidence', HERE/'evidence/COG002-portable-result.json')
    schema = {**Q.S.SC, 'voltage2': ['obj','U'], 'current2': ['obj','I']}
    work.mkdir(); folder = work/'derived'; folder.mkdir()
    with ExitStack() as stack:
        for module in (Q, coordinator, mb6_native):
            stack.enter_context(patch.object(module, 'ENGINE_SHA256', ENGINE))
        stack.enter_context(patch.object(Q.S, 'SC', schema))
        with Q.Lab(Q.initialize(work/'lab'), engine) as lab:
            # New inputs, not COG-002 training/held-out rows. Existing source rules.
            facts = [[p, e, v] for e,u,r,v2 in [('bus_a','8','4','2'), ('bus_zero','7','3','0')]
                     for p,v in [('voltage',u),('resistance',r),('voltage2',v2)]]
            Q.seed(lab, facts, ('ohm-current','electrical-power'))
            Q.fixture_body(lab, Q.C.rule(['current2','?c','?v'], [['power','?c','?p'],['voltage2','?c','?u']],
                                         [['calc','div','I','?p','?u','?v']]))
            result = route_fn(lab, proposal, 'current2', ['voltage','resistance','voltage2'],
                           ['bus_a','bus_zero','bus_a'], folder)
    (work/'result.json').write_bytes(R.canonical(result))
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--engine',type=Path,required=True); ap.add_argument('--work',type=Path,required=True)
    a = ap.parse_args()
    try:
        print(json.dumps(demo(a.engine.resolve(),a.work.resolve()),allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(json.dumps({'status':'HOLD_NATIVE_LINK','reason':str(exc)[:400],'retry':False,'authority':False}))
        raise SystemExit(2)

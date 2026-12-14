"""COG-001: one bounded, offline cognitive workflow on existing BCE/RACA.
No network, training, model call, new solver or canonical memory writer.
The optional demo seeds only a fresh disposable lab using reviewed BCE rules.
"""
import argparse
import json
import os
import re
import shutil
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

import cognitive_frames as F

ENGINES = {
    'e705dd71898e18f2469b4b1479d35e385ab91e5fb2801660a71c2356633d6b10': 'mb6-direct',
    'd3c92c6406dd7fe2a13ed9fd8c187ea63e3651e42870859b5330473df44e125f': 'raca-r1-experimental',
}
PLAN_POLICY = 'raca-executable-v1'


def read_json(path):
    with Path(path).open('rb') as f:
        return F.strict_json(f.read(F.MAX_BYTES + 1))


def local_folder(path, lab):
    F.require(path is not None, 'explicit symbol directory required')
    path = Path(path)
    F.require(path.is_dir() and not path.is_symlink() and not path.is_junction(),
              'ordinary disposable symbol directory required')
    path = path.resolve()
    root = Path(lab.path).resolve()
    installed = (Path.home() / 'AppData' / 'Local' / 'BCEStudio').resolve()
    F.require(not path.is_relative_to(root) and not root.is_relative_to(path)
              and not path.is_relative_to(installed) and not installed.is_relative_to(path),
              'symbol directory must be separate from canonical and installed stores')
    return path


def execute(lab, req, sha, mode='direct', symbols=None, symbol_id=None,
            proposal=None, approved=None, total_budget=20000):
    import qualify_native as Q
    import executable_catalog as E
    import structural as R
    from coordinator import valid_goal
    from adapters import translate
    started = time.monotonic()
    def parse(text, lang):
        mapped = translate({'language': lang, 'question': text, 'facts': []})
        return mapped[0] if mapped is not None else None
    intent = F.interpret(req, parse, valid_goal, proposal, approved)
    if intent['status'] != 'READY':
        return {**intent, 'model_calls': 0, 'native_calls': 0}
    group = F.batch(intent, total_budget)
    goals, per = group['goals'], group['per_goal']
    exe = lab.native_exe
    identity, db, _, _ = Q.binding(lab)
    binding = {**identity, 'engine_sha256': sha, 'policy': PLAN_POLICY}
    F.require(Q.file_sha(exe) == sha and sha in ENGINES, 'engine identity')
    size = db.stat().st_size
    free = shutil.disk_usage(tempfile.gettempdir()).free
    resources = {'backend': 'native-cpu', 'cpu_logical_observed': os.cpu_count(),
                 'process_limit_bytes': 256 * 1024**2, 'cpu_limit_seconds': 5,
                 'wall_limit_seconds': 10, 'snapshot_copy_bytes': size,
                 'scratch_disk_free_bytes': free, 'native_peak_bytes': None,
                 'gpu_backend': None, 'vram_allocated_bytes': None,
                 'policy': 'one grouped read-only session; no accelerator admitted'}
    F.require(free >= size + 1024**2, 'insufficient scratch space')
    record = None
    if mode == 'direct':
        F.require(symbol_id is None, 'direct mode has no symbol')
        requests = [Q.query(goal, per) for goal in goals]
    else:
        F.require(mode in ('compile', 'reuse') and ENGINES[sha] == 'raca-r1-experimental',
                  'plan requires the pinned RACA candidate')
        F.require(len({g[0] for g in goals}) == 1 and all(g[2] == '?v' for g in goals),
                  'plan requires one output predicate and variable goal')
        folder = local_folder(symbols, lab)
        plan = {'op': 'raca_plan_batch', 'goals': goals, 'budget': total_budget,
                'per_goal': per, 'mode': 'plan'}
        if mode == 'reuse':
            F.require(type(symbol_id) is str and re.fullmatch('[a-f0-9]{64}', symbol_id), 'symbol id')
            record = E.load(folder / (symbol_id + '.json'), binding)
            plan['expected'] = record['descriptor']
        else:
            F.require(symbol_id is None, 'compile mode has no prior symbol')
        requests = [plan]
    run, actual, manifest, cells, _ = Q.session(lab, exe, sha, requests, identity)
    F.require(actual == identity and len(run['values']) == len(requests), 'session binding/frames')
    if mode == 'direct':
        env = None
        responses = run['values']
        compile_work = 0
    else:
        env = run['values'][0]
        F.require(env['complete'] is True and env['work'] <= total_budget, 'plan envelope')
        responses = env['results']
        compile_work = env['compile_work']
        if record is not None:
            F.require(env['compiled'] is True and env['descriptor'] == record['descriptor'],
                      'stored symbol not recertified')
    rows = []
    for goal, raw in zip(goals, responses, strict=True):
        receipt = Q.receipt(goal, raw, per, binding, manifest, cells)
        rows.append({'receipt': receipt, 'proof': raw['proof']})
    works = [r['receipt']['charged_work'] for r in rows]
    charged = None if any(v is None for v in works) else sum(works) + compile_work
    F.require(charged is None or charged <= total_budget, 'group budget')
    if env is not None:
        F.require(charged is not None and charged == env['work'], 'plan work accounting')
    packet, evidence = F.compact(intent, group, rows, binding)
    saved = None
    if mode == 'compile' and env['compiled'] is True:
        rules = {s['rule'] for s in env['descriptor']['steps'] if s['rule'] is not None}
        witnessed = any(r['receipt']['verified'] and rules <= {n['cell'] for n in r['proof']}
                        for r in rows)
        if rules and witnessed and charged is not None:
            saved = R.persist(folder, E.capture(binding, env)).stem
    return {'status': 'HOLD' if charged is None else 'COMPLETE', 'packet': packet,
            'evidence': evidence, 'binding': binding, 'resources': resources,
            'symbol': {'stored_record_id': saved, 'recertified_record_id': symbol_id,
                       'compiled': bool(env and env['compiled']),
                       'fallback_reason': env.get('fallback_reason') if env else None},
            'cost': {'logical_goals': group['logical_goals'], 'unique_goals': group['unique_goals'],
                     'allocated_work_cap': total_budget, 'charged_work': charged,
                     'compile_work': compile_work, 'native_calls': 1, 'model_calls': 0,
                     'model_tokens': None, 'packet_bytes': len(F.canonical(packet)),
                     'evidence_bytes': len(F.canonical(evidence)),
                     'native_session_ms': run.get('elapsed_ms'),
                     'elapsed_ms': round((time.monotonic() - started) * 1000, 3)}}


def demo(root, exe, sha, Q):
    F.require(ENGINES[sha] == 'raca-r1-experimental', 'demo requires retained RACA engine')
    installed = (Path.home() / 'AppData' / 'Local' / 'BCEStudio').resolve()
    root = Path(root).resolve()
    F.require(not root.exists() and not root.is_relative_to(installed), 'fresh disposable demo root')
    root.mkdir()
    folder = root / 'symbols'; folder.mkdir()
    labpath = Q.initialize(root / 'lab')
    with Q.Lab(labpath, exe) as lab:
        facts = [[p, e, v] for e, u, r in [('pump', '12', '3'), ('fan', '9', '3'),
                                        ('heater', '15', '5')]
                 for p, v in [('voltage', u), ('resistance', r)]]
        Q.seed(lab, facts, ('ohm-current', 'electrical-power'))
        first = execute(lab, F.request(['What is the power of pump?', 'What is the power of pump?',
                                        'What is the power of fan?'], 'EN'), sha, 'compile', folder)
    saved = first.get('symbol', {}).get('stored_record_id')
    if not saved:
        return {'status': 'HOLD_NO_SYMBOL', 'first': first, 'reuse': None}
    with Q.Lab(labpath, exe) as lab:
        second = execute(lab, F.request(['What is the power of heater?'], 'EN'),
                         sha, 'reuse', folder, saved)
    first_rows = first['packet']['results']
    second_rows = second.get('packet', {}).get('results', [])
    expected_first = [[['power', 'pump', '48']], [['power', 'fan', '27']]]
    expected_second = [[['power', 'heater', '45']]]
    ok = (first['status'] == second.get('status') == 'COMPLETE'
          and first['packet']['slots'] == [0, 0, 1]
          and [r['matches'] for r in first_rows] == expected_first
          and [r['matches'] for r in second_rows] == expected_second
          and all(r['verified'] for r in first_rows + second_rows)
          and second.get('symbol', {}).get('recertified_record_id') == saved)
    return {'status': 'PASS_DEMO' if ok else 'HOLD_DEMO', 'first': first, 'reuse': second,
            'scope': 'source-derived plan, same revision, new entity; not autonomous induction'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--engine', required=True, type=Path)
    ap.add_argument('--lab', type=Path); ap.add_argument('--request', type=Path)
    ap.add_argument('--symbols', type=Path); ap.add_argument('--symbol')
    ap.add_argument('--mode', choices=('direct', 'compile', 'reuse'), default='direct')
    ap.add_argument('--proposal', type=Path); ap.add_argument('--approve-proposal')
    ap.add_argument('--budget', type=int, default=20000)
    ap.add_argument('--demo-root', type=Path)
    args = ap.parse_args()
    import qualify_native as Q
    import coordinator
    import mb6_native
    sha = Q.file_sha(args.engine)
    F.require(sha in ENGINES, 'unrecognized executable; no automatic build/download')
    # Exact same scoped pin replacement used by RACA qualification; no source edit.
    with ExitStack() as stack:
        for module in (Q, coordinator, mb6_native):
            stack.enter_context(patch.object(module, 'ENGINE_SHA256', sha))
        if args.demo_root:
            F.require(args.lab is None and args.request is None and args.proposal is None
                      and args.symbols is None and args.symbol is None and args.approve_proposal is None
                      and args.mode == 'direct' and args.budget == 20000, 'demo is isolated')
            return demo(args.demo_root, args.engine, sha, Q)
        F.require(args.lab is not None and args.request is not None and (args.lab / 'CURRENT').is_file(),
                  'existing isolated lab and request required')
        req = read_json(args.request)
        F.require(type(req) is dict and set(req) == {'questions', 'language'}, 'request fields')
        proposal = read_json(args.proposal) if args.proposal else None
        with Q.Lab(args.lab, args.engine) as lab:
            return execute(lab, F.request(req['questions'], req['language']), sha, args.mode,
                           args.symbols, args.symbol, proposal, args.approve_proposal, args.budget)


if __name__ == '__main__':
    try:
        print(json.dumps(main(), ensure_ascii=True, allow_nan=False))
    except (ValueError, OSError) as exc:
        print(json.dumps({'status': 'HOLD', 'reason': str(exc)[:300], 'retry': False}))
        raise SystemExit(2)

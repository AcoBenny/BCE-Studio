"""One offline Windows RACA development comparison against exact MB6; no live writes."""
import argparse
import json
import math
import os
import shutil
import statistics
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for section in ('BCE-022-R2', 'BCL-MB3', 'BCL-MB4', 'BCL-MB5', 'BCL-MB6'):
    sys.path.insert(0, str(ROOT / section))

from mb6_native import (B, S, Lab, ENGINE_SHA256, binding, digest, file_sha,
                        initialize, pack, receipt, require, run_session, status_matches)
from mb6_workload import make_lab, repeated, workloads
from coordinator import P
from common import C, fixture_body, seed
from controls import restore, revoke

BUDGET = 800
ARMS = ('mb6', 'disabled', 'enabled')


def ms(start):
    return round((time.monotonic() - start) * 1000, 3)


def query(goal, budget=BUDGET):
    return {'op': 'query', 'goal': goal, 'budget': budget, 'route': 'auto',
            'learn': False, 'trace': False}


def session(lab, exe, sha, requests, expected=None, allow_hold=False):
    started = time.monotonic()
    require(len(requests) <= 32 and len(pack(requests)) <= 65536, 'Frame cap')
    total = sum(v['budget'] for v in requests if v['op'] == 'query')
    require(total <= 20000, 'Group budget cap')
    identity, db, manifest, cells = binding(lab)
    require(expected is None or identity == expected, 'Stale snapshot binding')
    require(file_sha(exe) == sha, 'Executable identity changed')
    with tempfile.TemporaryDirectory() as temp:
        copy = Path(temp) / 'query.db'
        shutil.copyfile(db, copy)
        require(file_sha(copy) == identity['db_sha256'], 'Copy mismatch')
        run = run_session([exe, copy, B.canon(S.SC), '--gate'], requests,
                          memory=256 * 1024**2, cpu=5, wall=10, output=1024**2)
        require(file_sha(copy) == identity['db_sha256'], 'Read-only copy changed')
    require(binding(lab)[0] == identity and file_sha(exe) == sha, 'Source or executable changed')
    if not allow_hold:
        require(run['status'] == 'OK', 'Native transport HOLD: ' + str(run.get('reason')))
    return run, identity, manifest, cells, started


def group(lab, args, arm, cases, expected):
    exe = args.engine if arm == 'mb6' else args.candidate
    sha = ENGINE_SHA256 if arm == 'mb6' else args.candidate_sha
    requests = [{'op': 'cache', 'enabled': True}]
    if arm == 'enabled':
        requests.append({'op': 'raca_policy', 'enabled': True})
    offset = len(requests)
    requests.extend(query(case['goal'], case.get('budget', BUDGET)) for case in cases)
    requests.append({'op': 'metrics'})
    run, identity, manifest, cells, started = session(lab, exe, sha, requests, expected)
    require(len(run['values']) == len(requests), 'Partial frames')
    bound = {**identity, 'engine_sha256': sha, 'policy': 'raca-v02-' + arm}
    rows = [receipt(case['goal'], value, case.get('budget', BUDGET), bound, manifest, cells)
            for case, value in zip(cases, run['values'][offset:-1], strict=True)]
    for case, row in zip(cases, rows, strict=True):
        require(status_matches(row) == (case['status'], sorted(case['matches'])),
                'Oracle mismatch: ' + case['id'])
        require(row['verified'] == (case['status'] == 'OK'), 'Proof authority mismatch')
    metrics = run['values'][-1]
    if arm == 'enabled':
        p = metrics['raca']
        require(p['enabled'] and p['window_entries'] <= 64 and p['window_observations'] <= 64,
                'RACA policy cap')
        require(p['eligible_misses'] == p['admission_attempts'] + p['skipped'], 'Policy accounting')
    else:
        require('raca' not in metrics, 'Default policy not disabled')
    require(all(row['charged_work'] is not None for row in rows), 'Unknown work charge')
    return {'arm': arm, 'wall_ms': ms(started), 'charged_work': sum(row['charged_work'] for row in rows),
            'rows': rows, 'metrics': metrics, 'native_session_ms': run.get('elapsed_ms'),
            'native_io': run.get('io'), 'worker_peak_actual_bytes': None}


def compare(base, candidate):
    a, b = [v['wall_ms'] for v in base], [v['wall_ms'] for v in candidate]
    p95 = lambda v: sorted(v)[math.ceil(.95 * len(v)) - 1]
    w0, w1 = (sum(v['charged_work'] for v in seq) for seq in (base, candidate))
    saving = statistics.median(x - y for x, y in zip(a, b, strict=True)) / statistics.median(a)
    work_gain = 1 - w1 / w0 if w0 else None
    tail = p95(b) / p95(a) - 1
    return {'paired_wall_reduction': saving, 'work_reduction': work_gain, 'p95_regression': tail,
            'baseline_work': w0, 'candidate_work': w1,
            'benefit_signal': tail <= .1 and (saving >= .1 or (work_gain or 0) >= .2)}


def structural(lab, args, checks):
    identity, _, manifest, cells = binding(lab)
    edges = [(cid, b) for cid, b in cells.items() if b['kind'] == 'fact' and b['atom'][0] == 'edge']
    left, right = edges[0], edges[1]
    rules = [(cid, b) for cid, b in cells.items() if b['kind'] == 'rule']
    outer = next((cid, b) for cid, b in rules if b['head'][0] == 'power')
    inner = next((cid, b) for cid, b in rules if b['head'][0] == 'current')
    at = next(i for i, atom in enumerate(outer[1]['body']) if atom[0] == 'current')
    requests = [{'op': 'raca_refine', 'left': left[0], 'right': right[0]},
                {'op': 'raca_fold', 'outer': outer[0], 'inner': inner[0], 'at': at}]
    run, _, _, _, _ = session(lab, args.candidate, args.candidate_sha, requests, identity)
    refine, fold = run['values']
    for value in (refine, fold):
        require(value['status'] == 'PROVISIONAL' and value['authority'] is False
                and value['learned'] is None, 'Preview granted authority')
    x, y = left[1]['atom'], right[1]['atom']
    common = [{'position': i, 'value': x[i]} for i in range(1, len(x)) if x[i] == y[i]]
    delta = [{'position': i, 'left': x[i], 'right': y[i]} for i in range(1, len(x)) if x[i] != y[i]]
    require(refine['sources'] == [left[0], right[0]] and refine['common'] == common
            and refine['differences'] == delta and all(manifest['sources'].get(cid) for cid in refine['sources']),
            'REFINE differential or source mismatch')
    macro = {**fold['candidate'], 'kind': 'macro', 'deps': [outer[0], inner[0]], 'at': at}
    P.macro_check(macro, cells)
    require(fold['candidate_id'] == digest(fold['candidate']) and fold['dependencies'] == macro['deps'],
            'FOLD identity mismatch')
    checks['structural_previews'] = {'refine': refine, 'fold': fold, 'binding': identity}
    invalid = [{'op': 'raca_refine', 'left': left[0], 'right': outer[0]},
               {'op': 'raca_fold', 'outer': outer[0], 'inner': inner[0], 'at': 999}]
    for request in invalid:
        rejected, *_ = session(lab, args.candidate, args.candidate_sha, [request], identity, True)
        require(rejected['status'] == 'HOLD', 'Unsupported preview accepted')
    checks['unsupported_previews'] = 'PASS'
    require(binding(lab)[0] == identity, 'Preview mutated source')


def lifecycle(args, checks):
    with Lab(initialize(args.work / 'revision'), args.engine) as lab:
        fact = ['edge', 'raca_a', 'raca_b']
        seed(lab, [fact], ('reach-direct', 'reach-recursive'))
        positive = {'id': 'revision-positive', 'goal': ['reach', 'raca_a', 'raca_b'],
                    'status': 'OK', 'matches': [['reach', 'raca_a', 'raca_b']]}
        known = binding(lab)[0]
        results = [group(lab, args, 'enabled', [positive] * 5, known)]
        revoke(lab, digest(S.clean_fact(fact)))
        revoked = binding(lab)[0]
        require(revoked != known, 'No revision change')
        try:
            session(lab, args.candidate, args.candidate_sha, [query(positive['goal'])], known)
        except ValueError as err:
            require('Stale snapshot binding' in str(err), 'Wrong rejection')
        else:
            raise ValueError('Stale revision accepted')
        unknown = {**positive, 'id': 'revision-revoked', 'status': 'UNKNOWN', 'matches': []}
        results.append(group(lab, args, 'enabled', [unknown] * 3, revoked))
        restore(lab, known['revision'])
        restored = binding(lab)[0]
        require(restored['db_sha256'] == known['db_sha256'] and restored['revision'] != known['revision'],
                'Restore identity not fresh')
        results.append(group(lab, args, 'enabled', [positive] * 5, restored))
        checks['revision'] = results
        # Same-process refresh on a disposable database only. Never write the lab or installed store.
        identity, db, manifest, cells = binding(lab)
        cell = digest(S.clean_fact(fact))
        req = [{'op': 'raca_policy', 'enabled': True}, *[query(positive['goal']) for _ in range(4)],
               {'op': 'revoke', 'id': cell}, query(positive['goal']), {'op': 'metrics'}]
        require(len(pack(req)) <= 65536 and sum(v.get('budget', 0) for v in req) <= 20000, 'Fixture cap')
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / 'disposable.db'
            shutil.copyfile(db, copy)
            require(file_sha(copy) == identity['db_sha256'] and file_sha(args.candidate) == args.candidate_sha,
                    'Fixture binding')
            run = run_session([args.candidate, copy, B.canon(S.SC), '--write', '--gate'], req,
                              memory=256 * 1024**2, cpu=5, wall=10, output=1024**2)
            require(run['status'] == 'OK' and len(run['values']) == len(req), 'Fixture transport HOLD')
            bound = {**identity, 'engine_sha256': args.candidate_sha, 'policy': 'raca-v02-fixture'}
            for response in run['values'][1:5]:
                row = receipt(positive['goal'], response, BUDGET, bound, manifest, cells)
                require(status_matches(row) == ('OK', positive['matches']), 'Pre-refresh mismatch')
            require(run['values'][5]['revoked'] == [cell], 'Unexpected revocation set')
            after = run['values'][6]
            require(after['status'] == 'UNKNOWN' and not after['matches'] and not after['proof']
                    and not after['cache_hit'], 'Stale positive after in-process refresh')
            require(run['values'][-1]['raca']['window_observations'] == 0, 'Stale policy statistics')
        require(binding(lab)[0] == identity and file_sha(args.candidate) == args.candidate_sha,
                'Fixture affected authoritative source')
        checks['same_process_refresh'] = 'PASS'
    with Lab(initialize(args.work / 'conflict'), args.engine) as lab:
        seed(lab, [['voltage', 'raca_conflict', '2'], ['voltage', 'raca_conflict', '3']], ('ohm-current',))
        case = {'id': 'conflict', 'goal': ['voltage', 'raca_conflict', '?v'], 'status': 'CONFLICT', 'matches': []}
        checks['conflict'] = [group(lab, args, arm, [case] * 2, binding(lab)[0]) for arm in ARMS]
    with Lab(initialize(args.work / 'contrary'), args.engine) as lab:
        seed(lab, [['edge', 'raca_a', 'raca_b']], ('reach-direct', 'reach-recursive'))
        fixture_body(lab, C.fact('!reach', 'raca_a', 'raca_z'))
        case = {'id': 'contrary', 'goal': ['reach', 'raca_a', 'raca_z'], 'status': 'REFUTED', 'matches': []}
        checks['contrary'] = [group(lab, args, arm, [case] * 2, binding(lab)[0]) for arm in ARMS]


def main(args):
    require(os.name == 'nt' and args.work.parent.is_dir() and not args.work.exists(), 'Disposable Windows workspace')
    require(not args.work.is_relative_to((Path.home() / 'AppData/Local/BCEStudio').resolve()), 'Installed BCE forbidden')
    require(file_sha(args.engine) == ENGINE_SHA256 and file_sha(args.candidate) == args.candidate_sha,
            'Executable pins differ')
    args.work.mkdir()
    result = {'status': 'HOLD', 'commit': args.commit, 'baseline_sha256': ENGINE_SHA256,
              'candidate_sha256': args.candidate_sha, 'independent_acceptance': 'HOLD',
              'model_calls': 0, 'workloads': {}, 'controls': {}}
    start = time.monotonic()
    try:
        facts, _, holdout = workloads()
        hot = holdout[7]
        other = holdout[10]
        require(hot['status'] == other['status'] == 'OK' and hot['goal'][-1] != '?v'
                and other['goal'][-1] != '?v', 'Ground positive workload required')
        lanes = {'unique': holdout, 'mixed': repeated(holdout), 'hot': [hot] * 20,
                 'shift': [hot] * 10 + [other] * 10}
        with Lab(make_lab(args.work / 'lab', args.engine, facts), args.engine) as lab:
            current = binding(lab)[0]
            for lane, cases in lanes.items():
                arms = {arm: [] for arm in ARMS}
                result['workloads'][lane] = {'arms': arms}
                for repeat in range(3):
                    for arm in ARMS[repeat:] + ARMS[:repeat]:
                        require(time.monotonic() - start < 800, 'Qualification wall cap')
                        arms[arm].append(group(lab, args, arm, cases, current))
                    for a, b in zip(arms['mb6'][-1]['rows'], arms['disabled'][-1]['rows'], strict=True):
                        require(a['proof_sha256'] == b['proof_sha256'] and a['charged_work'] == b['charged_work'],
                                'Disabled candidate drift')
                result['workloads'][lane]['enabled_vs_mb6'] = compare(arms['mb6'], arms['enabled'])
                result['workloads'][lane]['disabled_vs_mb6'] = compare(arms['mb6'], arms['disabled'])
            structural(lab, args, result['controls'])
        lifecycle(args, result['controls'])
        result['status'] = 'PASS_DEVELOPMENT_SEMANTICS'
        result['performance'] = ('BENEFIT_SIGNAL_NOT_ADMITTED' if any(v['enabled_vs_mb6']['benefit_signal']
                                  for v in result['workloads'].values()) else 'NO_BENEFIT')
    except Exception as err:
        result['reason'] = str(err)
        (args.work / 'error.local.log').write_text(traceback.format_exc(), encoding='utf-8')
    finally:
        result['elapsed_ms'] = ms(start)
        (args.work / 'results.local.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(result['status'], result.get('performance', result.get('reason', '')))
    return int(result['status'] == 'HOLD')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--commit', required=True)
    parser.add_argument('--candidate-sha', required=True)
    for arg in ('engine', 'candidate', 'work'):
        parser.add_argument('--' + arg, required=True, type=lambda s: Path(s).resolve())
    raise SystemExit(main(parser.parse_args()))

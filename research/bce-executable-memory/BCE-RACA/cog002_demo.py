"""One observation/transfer pilot. Oracle lives in controller, never in learner.
No LLM, native inference or network on the portable Python path.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from fractions import Fraction
from pathlib import Path
import cognitive_frames as F
import cog002_learning as C
import dag_worker as W
import dag_r1_library as L
import structural as R

HERE = Path(__file__).resolve().parent
HELPERS = ('cog002_learning.py', 'dag_worker.py', 'dag_r2_search.py', 'dag_r1_library.py', 'structural.py')


def oracle(x):
    # Independent reference, external to the learner. Invalid domain has no value.
    u, r, *v = map(Fraction, x)
    if r <= 0 or v and v[0] == 0:
        return None
    p = u * u / r
    return str(p / v[0] if v else p)


def label(rows):
    return [{'x': list(x), 'y': oracle(x)} for x in rows]


def request(types, out, rows):
    return {'types': types, 'out': out, 'observations': label(rows)}


def call(worker, packet):
    # New process and copied helper-only directory. This is not an OS sandbox.
    start = time.perf_counter()
    launch = 'import sys,runpy;sys.path.insert(0,sys.argv[1]);runpy.run_path(sys.argv[2],run_name="__main__")'
    p = subprocess.run([sys.executable, '-I', '-B', '-c', launch, str(worker), str(worker/'cog002_learning.py')],
                       cwd=worker, input=R.canonical(packet), capture_output=True, timeout=12)
    C.need(p.returncode == 0 and len(p.stdout) <= C.MAX_MESSAGE, 'learner HOLD: '+p.stdout.decode()[-300:])
    out = json.loads(p.stdout)
    C.need(out['authority'] is False and out['native_verified'] is False
           and out['request_sha256'] == R.identity(packet['request']), 'unbound learner result')
    return out, (time.perf_counter() - start) * 1000


def score(candidate, req, rows):
    e = W.tup(candidate); W.validate(e, req['types'])
    values = []
    for row in label(rows):
        status, value = W.evaluate(e, row['x'])
        actual = W.rendered((status, value))
        values.append({'x': row['x'], 'expected': row['y'], 'actual': actual,
                       'evaluation_status': status, 'correct': actual == row['y'] and (status == 'OK') == (row['y'] is not None)})
    return values


def run(engine, work):
    C.need(engine.is_file() and hashlib.sha256(engine.read_bytes()).hexdigest() == C.ENGINE, 'exact COG-001 engine')
    C.need(not work.exists(), 'fresh work directory required')
    work.mkdir(); worker = work/'learner'; worker.mkdir(); folder = work/'symbols'; folder.mkdir()
    for name in HELPERS:
        shutil.copyfile(HERE/name, worker/name)
    # Fixed inputs declared in source before execution, no target selection by learner.
    train = request(['U','R'], 'P', [('6','3'), ('-5','2'), ('3/2','1/2')])
    train_hold = [('7','4'), ('0','3'), ('-3/2','5/2'), ('4','0')]
    transfer = request(['U','R','U'], 'I', [('6','3','2'), ('4','2','8'), ('-5','5','-2')])
    transfer_hold = [('9','3','4'), ('-3','2','5'), ('0','2','7'), ('6','3','0')]
    t, t_ms = call(worker, {'op':'induce','request':train})
    C.need(t['status']=='PROVISIONAL_MINIMAL' and t['complete_minimal_stratum'] and t['candidate'], 'no unique learned abstraction')
    train_scores = score(t['candidate'], train, train_hold)
    C.need(all(x['correct'] for x in train_scores), 'training held-out disagreement')
    e = W.tup(t['candidate']); b = C.binding(C.ENGINE)
    record = {'format':R.FORMAT,'kind':'observation-symbol','authority':False,'native_verified':False,
              'binding':b,'training':train,'training_receipt_sha256':R.identity(t),
              'expression':e,'body':L.literal(e),'holdout':train_scores}
    t0=time.perf_counter(); path=R.persist(folder,record); persist_ms=(time.perf_counter()-t0)*1000
    symbol=path.stem
    # The training process has exited. Another process reopens the actual file.
    s,s_ms=call(worker,{'op':'compose','request':transfer,'folder':str(folder.resolve()),
                         'symbol_id':symbol,'engine_sha256':C.ENGINE})
    C.need(s['status']=='PROVISIONAL_GUIDED' and s['symbol_used']==symbol and s['candidate'], 'no actual symbol reuse')
    x=W.tup(s['candidate']);W.validate(x,transfer['types'])
    C.need(x[0]!=e[0] and len(W.nodes(x))==len(W.nodes(e))+1
           and any(L.match(W.tup(record['body']),n,True) is not None for n in W.nodes(x) if n!=x), 'not a new composed structure')
    transfer_scores=score(s['candidate'],transfer,transfer_hold)
    C.need(all(x['correct'] for x in transfer_scores),'new structure held-out disagreement')
    # One matched from-scratch comparison, not a qualification campaign.
    baseline,base_ms=call(worker,{'op':'induce','request':transfer})
    base_scores=score(baseline['candidate'],transfer,transfer_hold) if baseline['candidate'] else None
    # Model-facing typed references, not proof claims or token-saving claims.
    packet={'format':F.FORMAT,'kind':'learned-proposal','status':'PROVISIONAL_GUIDED',
            'authority':False,'native_verified':False,'symbol_ref':symbol,'types':transfer['types'],
            'out':transfer['out'],'expanded_expression':s['candidate'],
            'evidence_ref':R.identity(s),'next':'native-source-verification'}
    out={'status':'PASS_PORTABLE_FUNCTIONAL','native':'NOT_RUN','independent':'HOLD',
         'binding':b,'train_request':train,'train':t,'train_holdout':train_scores,
         'symbol_id':symbol,'symbol_bytes':path.stat().st_size,'persist_ms':persist_ms,
         'record':record,'transfer_request':transfer,'transfer':s,'transfer_holdout':transfer_scores,
         'baseline':baseline,'baseline_holdout':base_scores,
         'process_wall_ms':{'train':t_ms,'reuse':s_ms,'baseline':base_ms},
         'scope':'one observation-only typed callable, new wrapper and role binding; not R2 library gate',
         'converter_packet':packet,'converter_packet_bytes':len(F.canonical(packet)),
         'model_calls':0,'model_tokens':None,'native_calls':0,
         'resources':{'backend':'portable-python-cpu','gpu':None,'vram':None,'engine_executed':False}}
    out= json.loads(R.canonical(out))
    (work/'result.json').write_bytes(R.canonical(out))
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--engine',type=Path,required=True);ap.add_argument('--work',type=Path,required=True)
    a=ap.parse_args()
    print(json.dumps(run(a.engine.resolve(),a.work.resolve()),indent=2,allow_nan=False))

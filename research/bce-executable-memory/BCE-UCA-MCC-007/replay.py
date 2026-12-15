"""Fresh model-free diagnostic replay, and existing BCE Store admission boundary."""
import sys,json,time,resource,hashlib,zipfile,tempfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recognizer import Candidate,Query
p=Path(sys.argv[1]);r=json.loads((p/'receipt.json').read_text());t=time.perf_counter()
c=Candidate(p/'candidate.json',r['artifact_sha256'],True)
actual=[c.compare(*q) for q in r['test_inputs']];assert actual==r['test_predictions']
assert all(c.truth(q[0],q[1]) is None for q in r['test_inputs'])
assert all(c.truth('unknown','bird') is None for _ in range(1))
# Production loader refuses experimental candidate, even with correct digest.
try:Candidate(p/'candidate.json',r['artifact_sha256'])
except ValueError:pass
else:raise AssertionError('admitted quarantine')
checks=0
q=Query(c)
for i in range(65):
    subject='x'+chr(97+i//26)+chr(97+i%26)
    q.compare(subject,'bird','fish')
assert len(q.memo)==64 and q.seen.bit_count()==64;checks+=1
assert q.compare('xzz','bird','fish') is None;checks+=1
# Reuse actual prior Store/Convergence and zero-cell real artifact. No candidate becomes evidence.
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    src=Path(sys.argv[2]);old=Path(sys.argv[3])
    with zipfile.ZipFile(src) as z:
        raw=z.read('runtime.py');assert hashlib.sha256(raw).hexdigest()=='07e5a5ad3899e06689a15426c4f24d8c30c491cfae2908a2866b51ade0871168';(td/'runtime.py').write_bytes(raw)
    with zipfile.ZipFile(old) as z:(td/'cells.sqlite').write_bytes(z.read('conversion/cells.sqlite'))
    sys.path.insert(0,str(td));from runtime import Store,Query as BCEQuery,Convergence
    with Store(td/'cells.sqlite','307e8b6f13070bb1d1c34c00896dc332c5ffdbb2d099f642ffaa0fc80d15f923') as store:
        assert store.size==0 and BCEQuery(store).read('eagle:0') is None;checks+=1
        conv=Convergence(BCEQuery(store));assert conv.add('category',True);assert conv.result()['confirmed']==[];checks+=1
        assert store.current();checks+=1
    # Candidate JSON cannot be opened as admitted BCE SQLite artifact.
    try:Store(p/'candidate.json',r['artifact_sha256'])
    except Exception as e:assert type(e).__name__ in ('DatabaseError','ValueError');checks+=1
    else:raise AssertionError('wrong artifact accepted')
assert not any(k in sys.modules for k in ('torch','numpy','transformers'))
print(json.dumps({'scope':'QUARANTINED','pairs':len(actual),'parity':len(actual),'truth_covered':0,'checks':checks,'seconds':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True))

"""New reserved-migration governor on exact prior fresh FCR011 task digests.
No previous comparator or source extraction replay."""
import governor11 as g
import json,pathlib,subprocess,sys,tempfile
e=g.e
def run():
    old=json.loads((pathlib.Path(__file__).parent/'receipt.json').read_text())
    flows=[('mixed',g.d.source6.draw('f011'*16)[:112]),('noise',list(g.fresh('noise'))),('local',list(g.fresh('local')))]
    rows=[]
    for name,draw in flows:
        tasks=[dict(q=x['oracle']['initial'],cols=list(map(list,zip(*x['oracle']['transition'])))) for x in draw]
        e.ok(e.sha(tasks)==next(x['task_sha'] for x in old['lift'] if x['scenario']==name))
        ref=e.ref_results(tasks,'recursive')
        for mode in ('gov-r2048','gov-r4096'):
            r=subprocess.run([sys.executable,g.__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode=mode,scenario=name)),text=True,capture_output=True,check=True)
            rows.append(json.loads(r.stdout))
    # Small distinct index control: repeated same-size replacement, delete,
    # reuse free slot, compact and check full state+file accounting.
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        path=pathlib.Path(tmp);m=g.Counter();s=g.Reclaim(path/'index',m,'fixed',False)
        s.set(1,0,1);a=s.dir[0];s.set(1,1,2);b=s.dir[0]
        e.ok(a!=b);e.ok(s.free_bytes>0)
        s.set(1,2,3);e.ok(s.dir[0]==a);e.ok(s.get(1)==(2,3))
        s.set(1025,3,4);s.delete(1);e.ok(s.get(1) is None);e.ok(s.get(1025)==(3,4))
        e.ok(s.live_bytes+s.free_bytes==s.f.seek(0,2));s.compact(lambda:None)
        e.ok(s.free_bytes==0);e.ok(s.live_bytes==s.f.seek(0,2));e.ok(list(s.items())==[(1025,3,4)])
        s.close()
    return dict(checks=e.checks+sum(r['checks'] for r in rows),rows=rows,freelist_checks=10,limitations='New reserved-governor variants only, identical verified task digests. Model bounds exclude Python/runtime/native/system RAM; migration and compaction admission projections are not proof of actual hard cap.')
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))

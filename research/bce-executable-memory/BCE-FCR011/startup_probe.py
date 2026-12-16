"""New direct-stream startup routing; only new modes on digest-bound tasks."""
import governor11 as g
import json,pathlib,subprocess,sys
e=g.e
def run():
    old=json.loads((pathlib.Path(__file__).parent/'receipt.json').read_text())
    flows=[('mixed',g.d.source6.draw('f011'*16)[:112]),('noise',list(g.fresh('noise'))),('local',list(g.fresh('local')))]
    rows=[]
    for name,draw in flows:
        tasks=[dict(q=x['oracle']['initial'],cols=list(map(list,zip(*x['oracle']['transition'])))) for x in draw]
        e.ok(e.sha(tasks)==next(x['task_sha'] for x in old['lift'] if x['scenario']==name))
        ref=e.ref_results(tasks,'recursive')
        for mode in ('gov-s2048','gov-s4096'):
            r=subprocess.run([sys.executable,g.__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode=mode,scenario=name)),text=True,capture_output=True,check=True)
            rows.append(json.loads(r.stdout))
    return dict(checks=e.checks+sum(r['checks'] for r in rows),rows=rows,limitations='New direct-stream startup comparator only; routing uses existing snapshot count hint, CRC verified on restore; no future access. Managed model not full process RAM or actual hard cap.')
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))

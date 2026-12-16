"""New streaming hybrid competitor, digest-bound original FCR010 tasks."""
import paged10 as p
import json,pathlib,subprocess,sys
e=p.e
def run():
    old=json.loads((pathlib.Path(__file__).parent/'receipt.json').read_text())
    flows=[('mixed',p.d.source6.draw('f010'*16)[:112]),('noise',p.d.source6.draw('a010'*16)[96:]),('local',list(p.new_local()))]
    rows=[]
    for name,draw in flows:
        tasks=[dict(q=x['oracle']['initial'],cols=list(map(list,zip(*x['oracle']['transition'])))) for x in draw]
        e.ok(e.sha(tasks)==next(x['task_sha'] for x in old['lift'] if x['scenario']==name))
        ref=e.ref_results(tasks,'recursive')
        r=subprocess.run([sys.executable,p.__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode='hybrid-bulk',scenario=name)),text=True,capture_output=True,check=True)
        rows.append(json.loads(r.stdout))
    return dict(checks=e.checks+sum(r['checks'] for r in rows),rows=rows,limitations='New streaming migration/rebuild comparator only, same verified task digests. 512 B pending-payload threshold, not whole RAM; no claim optimal cost or hysteresis reversal.')
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))

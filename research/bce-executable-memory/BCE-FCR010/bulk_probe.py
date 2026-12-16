"""New streaming-rebuild competitor on verified fresh FCR010 task digests.
No previous comparator or source extraction replay."""
import paged10 as p
import json,pathlib,subprocess,sys,tempfile
e=p.e
def run():
    old=json.loads((pathlib.Path(__file__).parent/'receipt.json').read_text())
    flows=[('mixed',p.d.source6.draw('f010'*16)[:112]),('noise',p.d.source6.draw('a010'*16)[96:]),('local',list(p.new_local()))]
    rows=[]
    for name,draw in flows:
        tasks=[dict(q=x['oracle']['initial'],cols=list(map(list,zip(*x['oracle']['transition'])))) for x in draw]
        e.ok(e.sha(tasks)==next(x['task_sha'] for x in old['lift'] if x['scenario']==name))
        ref=e.ref_results(tasks,'recursive')
        r=subprocess.run([sys.executable,p.__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode='paged-bulk',scenario=name)),text=True,capture_output=True,check=True)
        rows.append(json.loads(r.stdout))
    # Fault and immutable page checks on separate small fixture, not grammar replay.
    with tempfile.TemporaryDirectory(dir='.') as tmp:
        path=pathlib.Path(tmp);m=p.Counter();s=p.BulkPaged(path/'index',m,'fixed')
        s.set(1,0,1);oldoff=s.dir[0];oldbytes=(path/'index').read_bytes()
        s.set(2,1,2);e.ok(s.dir[0]>oldoff);e.ok((path/'index').read_bytes().startswith(oldbytes))
        e.ok(s.get(1)==(0,1));e.ok(s.get(2)==(1,2));s.cache.buf.clear()
        offset=s.dir[0]-1;s.f.seek(offset+4);b=s.f.read(1);s.f.seek(offset+4);s.f.write(bytes([b[0]^1]))
        try:s.read_page(0);reject=False
        except ValueError:reject=True
        e.ok(reject);s.close()
    return dict(checks=e.checks+sum(r['checks'] for r in rows),rows=rows,immutable_page_and_crc_checks=5,limitations='Same verified task digests; only new bulk competitor rerun, oracle reference computed for new comparator. Derived page corruption rejected on uncached access, canonical snapshot/journal remains recovery authority. No hardware crash.')
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))

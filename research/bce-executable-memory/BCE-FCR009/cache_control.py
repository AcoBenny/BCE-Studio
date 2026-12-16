"""One additional fixed-capacity competitor on exact existing locality input.
No previous comparator or source extraction replay."""
import experiment9 as d, custodian, audit, random, json, pathlib, sys, subprocess
e=d.e
def run():
    rng=random.Random(90919);cols=[list(range(1,8))+[0]]+[rng.sample(range(8),8) for _ in range(3)]
    tasks=[]
    for i in range(64):
        o=dict(alphabet=list('uvwx'),outputs=['k'+str(j) for j in range(8)],initial=rng.randrange(8),transition=list(map(list,zip(*cols))),output_map=['k'+str(j) for j in range(8)])
        custodian.compile_fixture(o,rng) # advance identical fixture RNG, no lift
        tasks.append(dict(q=o['initial'],cols=cols))
    previous=json.loads((pathlib.Path(__file__).parent/'probe-receipt.json').read_text())
    e.ok(e.sha(tasks)==previous['task_sha'])
    ref=e.ref_results(tasks,'recursive')
    r=subprocess.run([sys.executable,d.__file__,'--child'],input=json.dumps(dict(tasks=tasks,ref=ref,mode='disk-fixed128',scenario='local-repeat')),text=True,capture_output=True,check=True)
    row=json.loads(r.stdout)
    return dict(checks=e.checks+row['checks'],row=row,limitation='Same locality input and grammar reference recomputed only to qualify newly added fixed 128 B cache competitor; no historical FCR replay or prior competitor rerun.')
if __name__=='__main__':print(json.dumps(run(),separators=(',',':')))

"""Generate demo packets from fresh original FCR sources, no oracle labels."""
import json,sys,pathlib
import product
import source6
def generate(folder):
    folder=pathlib.Path(folder);folder.mkdir(parents=True,exist_ok=True)
    seed='13c0'*16;d=source6.draw(seed)[:3]
    packets={
      'initial':dict(nodes=['building','panel-a','panel-b','pump','isolated'],edges=[['building','panel-a'],['building','panel-b'],['panel-a','pump'],['panel-b','pump'],['pump','building']],facts=[
       dict(node='panel-a',source='inspection-a',fact='power_available',revision=0,sign=1),
       dict(node='panel-b',source='inspection-b',fact='power_available',revision=0,sign=1),
       dict(node='isolated',source='other-site',fact='power_available',revision=0,sign=-1)],
       machines=[dict(node=n,revision=0,source=x['source']) for n,x in zip(['panel-a','panel-b','pump'],d)]),
      'counterexample':dict(facts=[dict(node='panel-b',source='inspection-b',fact='power_available',revision=1,sign=-1)]),
      'correction':dict(facts=[dict(node='panel-b',source='inspection-b',fact='power_available',revision=2,sign=1)])}
    for n,p in packets.items():(folder/(n+'.json')).write_text(json.dumps(p),encoding='utf-8')
if __name__=='__main__':generate(sys.argv[1])

"""One CPU/RAM/storage functional observation, no native or model inference.
Read the retained COG-002 symbol without replaying learning or mutating memory.
"""
import argparse
import json
from pathlib import Path
import sys
import cognitive_frames as F
import cog004_resources as R

SYMBOL='125c37671eb448df19519dba705e32b385a160869d098f074aa3522603bcbdc9'
EVIDENCE='ee380a527ddb1ff46d778077d7f4b903a2a1fadaaf235cf18519a01ee8537988'


def run(folder,evidence):
    import hashlib
    raw=evidence.read_bytes();R.need(hashlib.sha256(raw).hexdigest()==EVIDENCE,'retained result identity')
    original=json.loads(raw);binding=original['record']['binding']
    memory=R.DerivedMemory(folder,4096);initial=R.sample(folder)
    ident=F.identity(['COG004','derived-metadata',binding]);zero=dict.fromkeys(R.KEYS,0)
    def read():return memory.read(SYMBOL,binding,R.sample(folder))
    def forbidden(*a,**k):raise AssertionError('unadmitted backend called')
    cpu=R.Backend('metadata-cpu','metadata',ident,'local-metadata','CPU',{**zero,'ram':R.MAX_RECORD*4},
                  {'RAM':0,'VRAM':0,'STORAGE':original['symbol_bytes']},None,None,(),True,read,lambda:R.sample(folder))
    gpu=R.Backend('gpu-unadmitted','metadata',ident,'unqualified-gpu','GPU',{**zero,'vram':R.MIB},
                  {'RAM':0,'VRAM':0,'STORAGE':original['symbol_bytes']},0,0,(),False,forbidden,lambda:R.sample(folder))
    router=R.Router([cpu,gpu]);rows=[]
    for cap in (4096,4096,0):
        memory.set_cap(cap)
        workload=F.identity([SYMBOL,cap,SYMBOL in memory.hot])
        r=router.dispatch('metadata',ident,workload)
        R.need(r['status']=='DISPATCHED' and r['backend']=='metadata-cpu' and r['rejected']['gpu-unadmitted']=='NOT_ADMITTED','dispatch')
        m=r.pop('result');R.need(m.pop('record')==original['record'],'recovered symbol differs')
        rows.append({'dispatch':r,'memory':m})
    R.need([x['memory']['tier'] for x in rows]==['STORAGE','RAM','STORAGE'],'tier transition')
    R.need([x['memory']['storage_read_bytes'] for x in rows]==[original['symbol_bytes'],0,original['symbol_bytes']],'read accounting')
    R.need(memory.bytes==0,'RAM copies not evicted')
    allowed=[['power','pump','?v']];req=F.request(['What is power of pump?']*2,'EN')
    # The converter uses the existing deterministic path, not a model substitute.
    parsed=R.prepare(req,lambda q,l:allowed[0],lambda g:g in allowed,allowed,router,ident)
    R.need(parsed['cost']['model_calls']==0 and not parsed['resource_receipts'],'known route model bypass')
    unknown=router.dispatch('model',ident,F.identity(req))
    R.need(unknown['status']=='HOLD_NO_COMPARABLE_ROUTE' and unknown['attempts']==0,'unadmitted model route')
    final=R.sample(folder);margin,floor=R.margins(initial)
    return {'status':'PASS_CPU_RAM_STORAGE_FLOW','host':sys.platform+' Python '+sys.version.split()[0],
            'symbol':SYMBOL,'initial':initial,'final':final,'metadata_floors':floor,'metadata_margins':margin,
            'rows':rows,'total_storage_read_bytes':sum(x['memory']['storage_read_bytes'] for x in rows),
            'avoided_application_read_bytes':original['symbol_bytes'],'evicted_ram_payload_bytes':original['symbol_bytes'],
            'known_logical_goals':2,'known_unique_goals':F.batch(parsed['intent'])['unique_goals'],
            'model_calls':0,'native_calls':0,'gpu_calls':0,'unknown_model_route':unknown,
            'scope':'actual application read/retained bytes; OS cache, physical SSD I/O and peak process memory not measured',
            'native_cog002':'NOT_RUN','real_model_cog003':'NOT_RUN','hardware_distribution':'NOT_RUN','independent':'HOLD'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--symbols',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.symbols,a.evidence),sort_keys=True,allow_nan=False))

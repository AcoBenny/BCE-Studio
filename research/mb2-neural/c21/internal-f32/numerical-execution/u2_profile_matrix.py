"""Original U2 technical profile prequalification, one physical host only."""
import hashlib,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
import studio_product as sp,adaptive_decoder as ad
from operation_report import runtime_digest
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
RUNTIME='6b8daf723049d570a7a8c658351a3936d350427d889bf28b2832e6838ef0b2dc'
def require(v,why):
    if not v:raise ValueError(why)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    brain=Path(sys.argv[1]).resolve();require(digest(brain)==BRAIN and runtime_digest()==RUNTIME,'identity')
    with tempfile.TemporaryDirectory(prefix='u2-profile-') as tmp:
        root=Path(tmp);rows=[];results=[];profiles=[]
        for budget in (1,8):
            p=sp.Profile(root,'profile'+str(budget));p.create(budget_mib=budget);profiles.append(p)
            v=sp.load(p,brain,BRAIN);o=sp.run(p,brain,BRAIN,'A quiet forest',4,expected_profile=v['receipt']['profile_digest'])
            g=o['result'];rc=o['receipt'];a=rc['allocation_plan'];require(o['route']=='NEURAL_C17' and a['device']=='cpu' and a['estimated_array_bytes']<=budget*1024**2 and rc['brain_sha256']==BRAIN,'allocation')
            results.append((g['selected_ids'],g['generated_ids'],g['text'],g['stop_reason'],g['kv_positions']))
            rows.append(dict(budget_mib=budget,estimated_array_bytes=a['estimated_array_bytes'],kv_bytes=a['kv_bytes'],cache_budget_bytes=a['cache_budget_bytes'],selected=rc['selected_count'],emitted=rc['emitted_count'],evaluated=rc['evaluated_count'],stop=g['stop_reason']))
        require(results[0]==results[1],'cross-profile fidelity')
        negatives=[]
        # Deliberately fake ONLY the host observation, not the admission implementation.
        for value,want in [(None,'RESOURCE_UNKNOWN'),(0,'LIMIT_EXCEEDED')]:
            with patch.object(sp,'available_ram',return_value=value):
                try:sp.run(profiles[0],brain,BRAIN,'A quiet forest',4)
                except ValueError as e:
                    rc=getattr(e,'receipt',{});require(rc.get('reason_code')==want and rc.get('evaluated_count') is None,'resource denial');negatives.append(dict(simulated_ram=value,reason=want,no_generation=True))
                else:raise ValueError('resource failure not refused')
        try:ad.Governor(1024**2,None,'gpu')
        except ValueError:gpu=True
        else:gpu=False
        require(gpu and digest(brain)==BRAIN,'GPU/original')
        print(json.dumps(dict(scope='INTERNAL_U2_ONE_HOST_TWO_REAL_ARRAY_PROFILES_NOT_HARDWARE_QUALIFICATION',runtime_digest=RUNTIME,brain_sha256=BRAIN,profiles=rows,exact_output_and_counts=True,simulated_negatives=negatives,unqualified_gpu_refused=gpu,brain_unchanged=True,physical_host_count=1,physical_portability='NOT_RUN',note='array estimate is not hard RSS cap'),indent=2))
if __name__=='__main__':main()

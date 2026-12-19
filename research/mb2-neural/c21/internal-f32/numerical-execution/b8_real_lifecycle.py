"""Actual Brain/production service + real ViewState lifecycle, not a physical GUI."""
import copy,hashlib,json,shutil,sys,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import adaptive_decoder as ad,studio_product as sp
from studio_view_state import ViewState
from operation_report import runtime_digest
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
RUNTIME='6b8daf723049d570a7a8c658351a3936d350427d889bf28b2832e6838ef0b2dc'
def require(v,why):
    if not v:raise ValueError(why)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
    brain=Path(sys.argv[1]).resolve();require(digest(brain)==BRAIN and runtime_digest()==RUNTIME,'identity')
    with tempfile.TemporaryDirectory(prefix='b8-real-') as tmp:
        work=Path(tmp);p=sp.Profile(work/'profiles','default');p.create()
        artifact=work/'brain.bcebrain';shutil.copyfile(brain,artifact);require(digest(artifact)==BRAIN,'copy')
        state=ViewState();state.select_brain(artifact,BRAIN);lt=state.begin('load');loaded=sp.dispatch('load',p,path=artifact,expected=BRAIN)
        require(state.accept(lt,loaded) and state.phase=='LOADED','load phase')
        profile=loaded['receipt']['profile_digest'];previous=loaded['receipt']['operation_id']
        checks={};rows=[];decoders=[];fresh=[];positions=[];old_ticket=None;old_out=None
        step=ad.AdaptiveDecoder.step
        def observed(self,token,**kw):
            if self.position==0:
                decoders.append(self);fresh.append(bool(np.all(self.k==0) and np.all(self.v==0)));positions.append([])
            positions[-1].append(self.position)
            return step(self,token,**kw)
        def refused(**kw):
            before=len(decoders);stream=[]
            try:sp.dispatch('run',p,path=artifact,expected=BRAIN,prompt='Small bird',limit=3,on_token=stream.append,**kw)
            except ValueError as exc:
                rc=getattr(exc,'receipt',{})
                return rc.get('status')=='REFUSED' and rc.get('evaluated_count') is None and not stream and len(decoders)==before,rc.get('reason_code')
            return False,None
        with patch.object(ad.AdaptiveDecoder,'step',observed):
            for i,prompt in enumerate(('A small bird','Two little birds flew away')):
                t=state.begin('run');require(t is not None,'run ticket')
                require(state.begin('run') is None,'duplicate worker ticket')
                if old_ticket is not None:
                    checks['stale_terminal_rejected']=not state.accept(old_ticket,old_out)
                    checks['stale_token_rejected']=not state.advance(old_ticket,'TOKEN',{'index':1,'piece':'stale'})
                stream=[]
                def event(e):
                    stream.append(e)
                    require(state.advance(t,'TOKEN',e),'actual UI stream')
                out=sp.dispatch('run',p,path=artifact,expected=BRAIN,prompt=prompt,limit=3,expected_profile=profile,parent_operation_id=previous,on_token=event)
                rc=out['receipt'];g=out['result']
                require(out['route']=='NEURAL_C17' and rc['brain_sha256']==BRAIN and rc['profile_digest']==profile and rc['parent_operation_id']==previous and rc['operation_id']!=previous,'operation linkage')
                require(rc['evaluated_count']==g['kv_positions'] and rc['selected_count']==len(g['selected_ids']) and rc['emitted_count']==len(g['generated_ids'])==len(stream),'receipt/stream')
                require(state.preview==g['text'] and state.accept(t,out) and state.preview==g['text'] and state.phase=='LOADED','result display')
                rows.append(dict(selected=rc['selected_count'],emitted=rc['emitted_count'],evaluated=rc['evaluated_count'],stop=g['stop_reason'],parent_link=True))
                previous=rc['operation_id'];old_ticket=t;old_out=out
            checks['two_distinct_request_decoders']=len(decoders)==2 and decoders[0] is not decoders[1]
            checks['fresh_zero_kv']=fresh==[True,True]
            checks['position_sequence']=all(x==list(range(len(x))) and len(x)==r['evaluated'] for x,r in zip(positions,rows))
            checks['released_kv']=all(d.k is None and d.v is None for d in decoders)
            checks['two_parent_linked_receipts']=len(rows)==2
            checks['unavailable_route_refused_no_forward'],route_reason=refused(expected_profile=profile,route='UNAVAILABLE')
            p.configure(budget_mib=8)
            checks['stale_profile_refused_no_forward'],profile_reason=refused(expected_profile=profile)
            p.configure(budget_mib=4)
            # Replace bytes of the private copy after it has already been loaded, never touch the original.
            with artifact.open('r+b') as f:f.seek(40);b=f.read(1);f.seek(40);f.write(bytes([b[0]^1]))
            checks['altered_brain_refused_no_forward'],brain_reason=refused(expected_profile=profile)
        checks['original_brain_unchanged']=digest(brain)==BRAIN
        require(all(checks.values()),str(checks))
        print(json.dumps(dict(scope='INTERNAL_B8_REAL_SERVICE_VIEWSTATE_NOT_PHYSICAL_GUI',runtime_digest=RUNTIME,brain_sha256=BRAIN,checks=checks,requests=rows,refusal_codes=[route_reason,profile_reason,brain_reason],test_instrumentation='observer wrapping actual decoder step, no replacement of arithmetic',no_physical_gui=True),indent=2))
if __name__=='__main__':main()

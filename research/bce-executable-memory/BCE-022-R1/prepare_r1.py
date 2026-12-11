"""Exact-source extension of BCE-022; historical files are not edited."""
import hashlib, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'BCE-022'))
from prepare_port import PINS, gitsha, sub
EXTRA={'BCE-022/cognition22.py':'4ca610cd6a933bdca5dbd10c0b51ee0ae78c6645','BCE-022/imagination22.py':'d5c615737f7df3df2c9710dc9c2ef116c0869953','BCE-022/plasticity22.py':'53a825e02d102b0be1e044acc8e823b81c1d130d','BCE-022/native_adapter.py':'d8e81a1e0fd3461bb8a43815fce5185549dc5c67','BCE-022/qualify.py':'3132a95d1aaa82a0e7fa6ced8ffbcdbfa6dba39c','BCE-022/test_port22.py':'444bfc17c4b5a1163388a696c6082d496e9c1640','BCE-022/prepare_port.py':'b4d1189c540c37a83033364a1ca484f0049ebb77'}
def read(p):
    raw=(ROOT/p).read_bytes()
    if gitsha(raw)!=(PINS|EXTRA)[p]:raise ValueError('Frozen mismatch: '+p)
    return raw.decode()
def build():
    for p in PINS|EXTRA:read(p)
    c=read('BCE-022/cognition22.py');i=read('BCE-022/imagination22.py');p=read('BCE-022/plasticity22.py');q=read('BCE-022/qualify.py');t=read('BCE-022/test_port22.py')
    c=sub(c,'from native_adapter import NativeRuntime, check_snapshot','from adapter_r1 import NativeRuntime, check_snapshot, add_checked')
    c=sub(c,'    def publish(self,db,sources,parent):', '''    def call(self,db,req,write=False):
        if not self.exe:return super().call(db,req,write)
        start=time.monotonic()
        try:
            if req['op']=='query':req={**req,'budget':20000,'learn':False,'route':'auto','trace':True}
            return NativeRuntime(self.exe,db,S.SC).request(req,write)
        except Hold as exc:raise ValueError(str(exc)) from exc
        finally:self.last={'op':req['op'],'elapsed_ms':(time.monotonic()-start)*1000,'engine':self.engine}
    def publish(self,db,sources,parent):''')
    c=sub(c,"for b,cid in zip(bodies,ids):need(r.add(b)==cid,'Unexpected cell identity')","add_checked(r,list(zip(bodies,ids)),False)")
    c=sub(c,"                for b in facts.values():r.add(b)\n                r.add(rule);row=", "                add_checked(r,[(b,k) for k,b in facts.items()]+[(rule,rule_id)],False);row=")
    i=sub(i,'import cognition22 as C','import cognition_r1 as C')
    p=sub(p,'import imagination22 as I','import imagination_r1 as I')
    # Validate all bundle rows in original order before sending a finite group of commands.
    p=sub(p,"                need(r.add(b,k=='macro')==cid,'Unexpected imported identity');cells[cid]=b;sources[cid]=src", "                cells[cid]=b;sources[cid]=src\n            C.add_checked(r,[(b,k) for k,b in cells.items()],True)")
    q=sub(q,'from prepare_port import build','from prepare_r1 import build');q=sub(q,'from plasticity22 import','from plasticity_r1 import');q=sub(q,'from native_adapter import NativeRuntime','from adapter_r1 import NativeRuntime\nfrom session import run_session');q=sub(q,"r=B.bounded([Path(exe),stage,B.canon(S.SC),'--write','--fixture','--gate'],{'op':'add','body':fact,'crash':phase})","r=run_session([Path(exe),stage,B.canon(S.SC),'--write','--fixture','--gate'],[{'op':'add','body':fact,'crash':phase}])")
    # Retain actual lifecycle/crash assertions; R1 transport tests are separate.
    a=q.index('def adapter_negative():');b=q.index('def native_crash(',a);q=q[:a]+"def adapter_negative():\n    return None # run test_session.py separately; no synthetic native claim\n\n"+q[b:]
    t=sub(t,'from plasticity22 import','from plasticity_r1 import',2)
    out={'cognition_r1.py':c,'imagination_r1.py':i,'plasticity_r1.py':p,'qualify_r1.py':q,'test_port_r1.py':t}
    for name,src in out.items():compile(src,name,'exec');(HERE/name).write_bytes(src.encode())
    return {name:gitsha(src.encode()) for name,src in out.items()}
if __name__=='__main__':print(json.dumps(build(),sort_keys=True))

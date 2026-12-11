"""Build-time, deterministic narrow source port; never alters historical files.
Run explicitly from the verified source package. No downloads or runtime code patching.
"""
import hashlib, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PINS={'BCE-019/cognition.py':'39b483dc31ba8d43defce8180fbeb83dd3fc8257','BCE-020/imagination.py':'d6b9cf14a4b75a151a6eb2aa370114f84aeb88c9','BCE-021/plasticity.py':'c4c0e5491f3247fb06ad35f77d2ccf1ef0855ab9','BCE-021/test_plasticity.py':'d3bd3d9ceb597723f2830d595f0460ff13cbdb13','BCE-011-D/src/main.rs':'e175a7e22449e118909f5f7da7a61cecb682184c','BCE-011-D/src/lib.rs':'b6302a577d9eb5ac9e375b6a78316feec4df802a','BCE-011-B/src/lib.rs':'69f2cf24a50f4dae0eb21e09830adaf2f9cdba01','BCE-011-A/src/lib.rs':'e092bc42f0c57fbf3b014e1de3b6154b34f96dba','BCE-011-D/Cargo.lock':'0417f439ea9efe274543d668b67ddc465be7a3b5','BCE-011-D/supervisor.py':'ad21864374ff82e754ae23034c0e3a3cb8848682','BCE-011-D/winjob.py':'4bcbee3c6b3be1f7220b4db90fe8d1ef30187af9','BCE-012/bridge.py':'cf07b124c6a49dfe66dd5f841683d65def8b62a1','BCE-017/studio.py':'9fc64f6b743d350c4d5f185b5c525e7673bdc02a','BCE-018/evolution.py':'814758e4e92d2d4592f9b3f1c617f8c7c9e9cf14','BCE-011-D/Cargo.toml':'dcaf8d864e186169db8480e2e9961ea2c7c79404','BCE-011-B/Cargo.toml':'c56cb3d710a1055da6e8accaeb0998146955b530','BCE-011-A/Cargo.toml':'f29bd4c3a45e86ad296452a9e805150e3850dfba','BCE-009/core.py':'c41c048b547883b116f05de2e722a5a97b44180a','BCE-009/adaptive.py':'d961fa9efd188f6ac949221ad47f2795586b5810','BCE-009/runtime.py':'9f2f6dbbb6e1cd150e4e9250ccd70042a9e0faf1','BCE-009/genesis.py':'2362cde6eb68a987254ab389e074b4684313a61c','BCE-011-D/serve.py':'a877b55aad095fd28414c2357db0fcac093dc351'}

def gitsha(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def read(path):
    raw=(ROOT/path).read_bytes()
    if gitsha(raw)!=PINS[path]:raise ValueError('Frozen source mismatch: '+path)
    return raw.decode('utf-8')
def sub(s,a,b,count=1):
    if s.count(a)!=count:raise ValueError('Unexpected source shape: '+a[:90])
    return s.replace(a,b)

def build():
    for path in PINS:read(path)
    c=read('BCE-019/cognition.py');i=read('BCE-020/imagination.py');p=read('BCE-021/plasticity.py')
    c=sub(c,'HERE=Path(__file__).resolve().parent',"HERE=Path(__file__).resolve().parent.parent/'BCE-019'")
    c=sub(c,'MAX_NATIVE=256','MAX_NATIVE=1024')
    c=sub(c,'class Store(E.Store):', '''from native_adapter import NativeRuntime, check_snapshot

class Store(E.Store):
    def runtime(self,db):
        return NativeRuntime(self.exe,db,S.SC) if self.exe else S.Runtime(db,S.SC)
    def publish(self,db,sources,parent):
        if self.exe:check_snapshot(self.exe,db,S.SC)
        return super().publish(db,sources,parent)''')
    c=sub(c,'        if self.exe:return super().commit(data,approval)\n','')
    c=sub(c,'r=S.Runtime(db,S.SC)','r=self.runtime(db)')
    c=sub(c,"need(not self.exe,'Composition validation is reference-only; native qualification pending');",'')
    c=sub(c,";need(not self.exe,'Composition validation is reference-only; native qualification pending')",'')
    c=sub(c,"stage=Path(td)/'compose.db';r=S.Runtime(stage,S.SC)","stage=Path(td)/'compose.db';r=self.runtime(stage)")
    # Candidate enumeration remains an explicit reference validator on a disposable DB.
    i=sub(i,'HERE=Path(__file__).resolve().parent',"HERE=Path(__file__).resolve().parent.parent/'BCE-020'")
    i=sub(i,'import cognition as C','import cognition22 as C')
    i=sub(i,"contract(v);need(not self.exe,'Imagination is reference-only; native qualification pending')",'contract(v)')
    i=sub(i,'r=S.Runtime(stage,S.SC)','r=self.runtime(stage)',2)
    i=sub(i,"'available':not bool(store.exe)","'available':True")
    i=sub(i,"data=(HERE/'imagination.html').read_bytes()","data=(HERE/'imagination.html').read_bytes().replace(b'OFFLINE / REFERENCE',b'OFFLINE / SELECTED ENGINE')")
    i=sub(i,"else:data=(C.HERE/'cognition.html').read_bytes()","else:data=(C.HERE/'cognition.html').read_bytes().replace(b'OFFLINE / REFERENCE',b'OFFLINE / SELECTED ENGINE')")
    p=sub(p,'HERE=Path(__file__).resolve().parent',"HERE=Path(__file__).resolve().parent.parent/'BCE-021'")
    p=sub(p,'import imagination as I','import imagination22 as I')
    p=sub(p,"        need(exe is None,'Plasticity is reference-only; native qualification pending')\n        super().__init__(path,None)",'''        super().__init__(path,exe)
        try:
            self.state()
            if exe:C.check_snapshot(self.exe,self.open()[1],S.SC)
        except BaseException:
            self.close();raise''')
    p=sub(p,'r=S.Runtime(db,S.SC)','r=self.runtime(db)',3)
    # validate_snapshot remains the independent algorithmic reference check.
    p=sub(p,"data=(HERE/'plasticity.html').read_bytes() if view=='/plasticity' else", "data=(HERE/'plasticity.html').read_bytes().replace(b'Plasticity 0.5',b'Plasticity 0.6 candidate').replace(b'Studio 0.5',b'Studio 0.6').replace(b'OFFLINE / REFERENCE',b'OFFLINE / SELECTED ENGINE') if view=='/plasticity' else")
    p=sub(p,"(I.HERE/'imagination.html').read_bytes().replace(b'<a", "(I.HERE/'imagination.html').read_bytes().replace(b'OFFLINE / REFERENCE',b'OFFLINE / SELECTED ENGINE').replace(b'<a")
    p=sub(p,"p.add_argument('--reference',action='store_true',required=True)","p.add_argument('--reference',action='store_true');p.add_argument('--exe')")
    p=sub(p,'    with Store(a.data,None) as s,server(s,a.port) as h:',"    if bool(a.exe)==a.reference:p.error('choose --exe or --reference explicitly')\n    with Store(a.data,a.exe) as s,server(s,a.port) as h:")
    t=read('BCE-021/test_plasticity.py');t=sub(t,'from plasticity import','from plasticity22 import',2);t=sub(t,"b'Plasticity 0.5'","b'Plasticity 0.6 candidate'")
    out={'cognition22.py':c,'imagination22.py':i,'plasticity22.py':p,'test_port22.py':t}
    expected={'cognition22.py':'4ca610cd6a933bdca5dbd10c0b51ee0ae78c6645','imagination22.py':'d5c615737f7df3df2c9710dc9c2ef116c0869953','plasticity22.py':'53a825e02d102b0be1e044acc8e823b81c1d130d','test_port22.py':'444bfc17c4b5a1163388a696c6082d496e9c1640'}
    if {name:gitsha(src.encode()) for name,src in out.items()}!=expected:raise ValueError('Generated source identity mismatch')
    for name,src in out.items():compile(src,name,'exec')
    for name,src in out.items():(HERE/name).write_bytes(src.encode('utf-8'))
    return {name:gitsha(src.encode()) for name,src in out.items()}
if __name__=='__main__':print(json.dumps(build(),sort_keys=True))

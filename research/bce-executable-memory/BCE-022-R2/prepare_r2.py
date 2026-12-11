"""Generate isolated R2 source from pinned historical blobs. Never edit frozen files."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'BCE-022-R1'))
import prepare_r1 as R1
from prepare_port import gitsha,sub
PINS={'BCE-022-R1/prepare_r1.py':'b32358359c5bf4b0eae22eae403a2eb070cac784','BCE-022-R1/session.py':'eaa7239a1a61a90ff9dc5a1528d1501bdfdf6854','BCE-022-R1/adapter_r1.py':'0da2afd6e91075ab77a8a07fb1cad8a76c8022e4','BCE-011-A/Cargo.toml':'f29bd4c3a45e86ad296452a9e805150e3850dfba','BCE-011-B/Cargo.toml':'c56cb3d710a1055da6e8accaeb0998146955b530','BCE-011-D/Cargo.toml':'dcaf8d864e186169db8480e2e9961ea2c7c79404','BCE-011-A/src/lib.rs':'e092bc42f0c57fbf3b014e1de3b6154b34f96dba','BCE-011-B/src/lib.rs':'69f2cf24a50f4dae0eb21e09830adaf2f9cdba01','BCE-011-D/src/lib.rs':'b6302a577d9eb5ac9e375b6a78316feec4df802a','BCE-011-D/src/main.rs':'e175a7e22449e118909f5f7da7a61cecb682184c','BCE-011-D/Cargo.lock':'0417f439ea9efe274543d668b67ddc465be7a3b5'}
DIAG='fn diag(phase:&str){if matches!(std::env::var("BCE_R2_DIAG").as_deref(),Ok("1")){eprintln!("BCE_R2_PHASE {}",phase);}}\n'
def read(p):
    raw=(ROOT/p).read_bytes()
    if gitsha(raw)!=PINS[p]:raise ValueError('Frozen mismatch '+p)
    return raw.decode()
def build():
    src={p:read(p) for p in PINS};r1=R1.build();out={}
    for p,s in src.items():
        if p.startswith('BCE-011-'):out['native/'+p]=s
    p='native/BCE-011-B/src/lib.rs';s=out[p];s=sub(s,'#[derive(Default)]\npub struct State','#[derive(Default,Clone)]\npub struct State');s=sub(s,'pub type R<T> = Result<T,String>;','pub type R<T> = Result<T,String>;\n'+DIAG);s=sub(s,' pub fn compose(&mut self,outer:',(HERE/'bulk.rs.inc').read_text()+' pub fn compose(&mut self,outer:');s=sub(s,'let tx=self.conn.transaction_with_behavior(TransactionBehavior::Immediate).map_err(err)?;if version(&tx)?!=self.version{return Err("external update: reopen".into())}tx.execute("INSERT INTO cell(slot,id,body,active) VALUES(?1,?2,?3,1)",params![n,rid,raw]).map_err(err)?;','diag("single_begin_wait");let tx=self.conn.transaction_with_behavior(TransactionBehavior::Immediate).map_err(err)?;diag("single_begin_done");if version(&tx)?!=self.version{return Err("external update: reopen".into())}tx.execute("INSERT INTO cell(slot,id,body,active) VALUES(?1,?2,?3,1)",params![n,rid,raw]).map_err(err)?;');s=sub(s,'self.poisoned=true;tx.commit().map_err(err)?;if crash=="postcommit"{std::process::exit(23)}self.st.insert(n,c)?;','self.poisoned=true;diag("single_commit_begin");tx.commit().map_err(err)?;diag("single_commit_end");if crash=="postcommit"{std::process::exit(23)}self.st.insert(n,c)?;');out[p]=s
    p='native/BCE-011-D/src/lib.rs';s=out[p]
    s=sub(s,'type Schema=Map<String,Vec<String>>;','type Schema=Map<String,Vec<String>>;\n'+DIAG)
    s=sub(s,' pub fn revoke(&mut self,id:', ' pub fn add_batch(&mut self,values:&[Value],crash:&str)->R<Value>{self.fresh()?;let r=self.store.add_batch(values,crash)?;diag("bulk_refresh_begin");self.refresh()?;diag("bulk_refresh_end");Ok(r)}\n pub fn revoke(&mut self,id:')
    s=sub(s,'self.store.add(b,false,crash)?;self.refresh()?;','self.store.add(b,false,crash)?;diag("single_refresh_begin");self.refresh()?;diag("single_refresh_end");');out[p]=s
    p='native/BCE-011-D/src/main.rs';s=out[p];s=sub(s,'const MAX_FRAME:',DIAG+'const MAX_FRAME:');s=sub(s,' "compose"=>',' "add_batch"=>{if !write{return Err("read-only runtime".into())}fields(v,&["op","bodies"],&["crash"])?;let crash=match v.get("crash"){None=>"",Some(x)=>{if !fixture{return Err("fixture-only crash".into())}let t=s(x)?;if !matches!(t,"precommit"|"postcommit"){return Err("crash phase".into())}t}};e.add_batch(v["bodies"].as_array().ok_or("bodies")?,crash)},\n "compose"=>');s=sub(s,'let mut e=Engine::open(Path::new(&a[1]),sc)?;','diag("open_begin");let mut e=Engine::open(Path::new(&a[1]),sc)?;diag("open_end");');s=sub(s,"let n=(&mut input).take(MAX_FRAME as u64+1).read_until(b'\\n',&mut raw)","diag(\"read_begin\");let n=(&mut input).take(MAX_FRAME as u64+1).read_until(b'\\n',&mut raw)");s=sub(s,'if n==0{break}if n>MAX_FRAME','diag("read_end");if n==0{break}if n>MAX_FRAME');s=sub(s,'let answer=match serde_json::from_slice','diag("handle_begin");let answer=match serde_json::from_slice');s=sub(s,'let mut bytes=serde_json::to_vec(&answer)','diag("handle_end");let mut bytes=serde_json::to_vec(&answer)');s=sub(s,'out.flush().map_err(|e|e.to_string())?}Ok(())','diag("flush_begin");out.flush().map_err(|e|e.to_string())?;diag("flush_end");}diag("exit");Ok(())');out[p]=s
    from session_patch import transform
    out["session_r2.py"]=transform(src["BCE-022-R1/session.py"])
    # R1 generator is used as the single source of lifecycle/UI integration.
    for old,new in [('cognition_r1.py','cognition_r2.py'),('imagination_r1.py','imagination_r2.py'),('plasticity_r1.py','plasticity_r2.py'),('qualify_r1.py','qualify_r2.py'),('test_port_r1.py','test_port_r2.py')]:
        raw=(ROOT/'BCE-022-R1'/old).read_bytes()
        if gitsha(raw)!=r1[old]:raise ValueError('Generated R1 mismatch')
        s=raw.decode()
        for a,b in [('adapter_r1','adapter_r2'),('cognition_r1','cognition_r2'),('imagination_r1','imagination_r2'),('plasticity_r1','plasticity_r2'),('prepare_r1','prepare_r2'),('from session import run_session','from session_r2 import run_session')]:s=s.replace(a,b)
        out[new]=s
    for p,s in out.items():
        if p.endswith('.py'):compile(s,p,'exec')
        target=HERE/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(s.encode())
    return {p:gitsha(s.encode()) for p,s in out.items()}
if __name__=='__main__':print(json.dumps(build(),sort_keys=True))

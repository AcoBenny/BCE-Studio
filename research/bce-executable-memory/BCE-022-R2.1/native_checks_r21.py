import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"BCE-022-R2"))
"""Actual Rust R2 bulk atomicity, identity, crash and authority checks; no fallback."""
import argparse,hashlib,json,sqlite3,tempfile,sys
from pathlib import Path
from contextlib import closing
from prepare_r2 import build
build()
from adapter_r2 import NativeRuntime,S,B,Hold,check_snapshot
from session_r2 import run_session

def require(ok,msg):
    if not ok:raise AssertionError(msg)

def receipt(exe,db,req,write=True,fixture=False):
    return run_session([exe,db,B.canon(S.SC),*(['--write'] if write else []),*(['--fixture'] if fixture else []),'--gate'],[req])

def facts(prefix,n):return [S.clean_fact(['edge',f'{prefix}{i}','end']) for i in range(n)]
def snap(exe,db):return NativeRuntime(exe,db,S.SC).request({'op':'snapshot'})
def output(name,r):
    print('BCE022_R2_CHECK '+json.dumps({'name':name,'receipt':{k:v for k,v in r.items() if k!='values'}},sort_keys=True),flush=True)

def checks(exe,root):
    db=root/'base.db';r=NativeRuntime(exe,db,S.SC);seed=facts('seed',8);r.add_many([(x,S.digest(x)) for x in seed]);original=B.file_state(db);original_snapshot=snap(exe,db);new=facts('new',4);ids=[S.digest(x) for x in new];tests=[]
    def stage(name):
        p=root/(name+'.db');p.write_bytes(original);return p
    def reject(name,req,write=True,fixture=False,setup=None):
        p=stage(name)
        if setup:setup(p)
        before=snap(exe,p);rr=receipt(exe,p,req,write,fixture);output(name,rr)
        require(rr['status']=='HOLD' and rr.get('reason')=='native rejection' and rr.get('returncode')==0 and rr.get('io',{}).get('stdout_frames')==1 and 'values' not in rr,name+' response');require(snap(exe,p)==before,name+' rollback');require(B.file_state(db)==original,'source changed');tests.append(name)
    reject('invalid_tail',{'op':'add_batch','bodies':new+[{'kind':'fact','atom':['invalid','x','y']}]})
    reject('raw_macro',{'op':'add_batch','bodies':new+[{'kind':'macro'}]})
    reject('empty',{'op':'add_batch','bodies':[]})
    reject('count_cap',{'op':'add_batch','bodies':facts('oversize',33)})
    reject('read_only',{'op':'add_batch','bodies':new},False)
    reject('fixture_authority',{'op':'add_batch','bodies':new,'crash':'precommit'})
    def revoked(p):NativeRuntime(exe,p,S.SC).revoke(S.digest(seed[0]))
    reject('revoked_tail',{'op':'add_batch','bodies':new+[seed[0]]},setup=revoked)
    def sql_abort(p):
        with closing(sqlite3.connect(p)) as c:
            # Trusted disposable fault fixture: second valid insert aborts SQL, not validation.
            c.execute("CREATE TRIGGER fixture_abort BEFORE INSERT ON cell WHEN NEW.id='"+ids[1]+"' BEGIN SELECT RAISE(ABORT,'fixture'); END");c.commit()
    reject('sql_abort',{'op':'add_batch','bodies':new},setup=sql_abort)
    p=stage('normal');rr=receipt(exe,p,{'op':'add_batch','bodies':[seed[0],*new,new[0]]});output('normal_duplicate',rr)
    require(rr['status']=='OK' and rr['values']==[{'ids':[S.digest(seed[0]),*ids,ids[0]],'inserted':4}],'duplicate semantics')
    a=snap(exe,p);require(a['sequence']==12 and len(a['cells'])==12,'sequence');require(a['cells'][:8]==original_snapshot['cells'],'old rows');require([x['id'] for x in a['cells'][8:]]==ids,'ordered cells');check_snapshot(exe,p,S.SC);tests.append('normal_duplicate')
    for phase,code,committed in [('precommit',17,False),('postcommit',23,True)]:
        p=stage(phase);rr=receipt(exe,p,{'op':'add_batch','bodies':new,'crash':phase},fixture=True);output(phase,rr)
        require(rr['status']=='HOLD' and rr['returncode']==code and 'values' not in rr,'crash receipt')
        # Open through trusted engine to reconcile rollback journal, then inspect complete snapshot.
        expected=a if committed else original_snapshot
        recovery=run_session([sys.executable,'-I','-S',Path(__file__).resolve().parent/'recovery_fixture.py',root,phase],[{'op':'recover_fixture'}])
        print('BCE022_R21_RECOVERY '+json.dumps({'phase':phase,'receipt':recovery},sort_keys=True),flush=True)
        require(recovery['status']=='OK','fixture recovery HOLD '+phase)
        recovered=root/(phase+'-recovered.db');B.file_state(recovered)
        observed=snap(exe,recovered);require(observed==expected,'crash atomicity '+phase)
        check_snapshot(exe,recovered,S.SC)
        require(B.file_state(db)==original and snap(exe,db)==original_snapshot,'original changed')
        print('BCE022_R21_CRASH_PASS '+json.dumps({'phase':phase,'cells':len(observed['cells']),'sequence':observed['sequence']},sort_keys=True),flush=True);tests.append(phase)
    require(B.file_state(db)==original and snap(exe,db)==original_snapshot,'original isolation')
    return tests

def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);exe=p.parse_args().exe.resolve();require(exe.is_file(),'Native executable missing; no fallback')
    with tempfile.TemporaryDirectory() as td:tests=checks(exe,Path(td))
    print('BCE022_R2_CHECKS '+json.dumps({'tests':tests,'count':len(tests),'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'status':'PASS_IN_SCOPE'},sort_keys=True),flush=True)
if __name__=='__main__':main()

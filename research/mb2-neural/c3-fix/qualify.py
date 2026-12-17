"""Focused corrective increment. No historical qualification replay."""
import copy,json,hashlib,os,sys,tempfile,zipfile,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ROOT))
import studio,unified_converter as u
checks=[]
def check(name,ok):
    if not ok:raise AssertionError(name)
    checks.append(name)
def refused(fn):
    try:fn()
    except (ValueError,FileExistsError):return True
    return False
def run():
    art={'schema':'BCE-LINEAR-1','source_sha256':'1'*64,'tensor':'model.q_proj.weight','rows':[[[j,1.0] for j in range(8)] for _ in range(32)]}
    x=[1.0]*64
    check('valid_replay',u.replay(art,x)==[8.0]*32)
    for name,row in [
      ('duplicate',[[0,1.0]]*8),('negative_index',[[-1,1.0]]+art['rows'][0][1:]),
      ('index_overflow',[[64,1.0]]+art['rows'][0][1:]),('boolean_index',[[True,1.0]]+art['rows'][0][1:]),
      ('empty',[]),('nonfinite',[[0,float('nan')]]+art['rows'][0][1:]),
      ('boolean_weight',[[0,True]]+art['rows'][0][1:]),('ragged',art['rows'][0][:-1])]:
        bad=copy.deepcopy(art);bad['rows'][0]=row
        check(name,refused(lambda:u.replay(bad,x)))
    bad=copy.deepcopy(art);bad['source_sha256']='bad'
    check('bad_digest_shape',refused(lambda:u.replay(bad,x)))
    bad=copy.deepcopy(art);bad['rows'][0][0][1]=1e308
    check('overflow_output',refused(lambda:u.replay(bad,[1e308]*64)))
    # Real source Studio graph + C3 knowledge, then complete backup and fresh restore.
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);studio.HOME=tmp/'old'
        # New small authored tensor checks compatibility of the converter with strict replay.
        tensor=tmp/'fixture.safetensors'
        data=struct.pack('<'+('f'*2048),*[float(i%7) for i in range(2048)])
        header=json.dumps({'model.q_proj.weight':{'dtype':'F32','shape':[32,64],'data_offsets':[0,len(data)]}}).encode()
        tensor.write_bytes(struct.pack('<Q',len(header))+header+data)
        converted=u.convert(tensor,hashlib.sha256(tensor.read_bytes()).hexdigest())
        check('conversion_replay_compatibility',len(u.replay(converted['artifact'],x))==32 and converted['admitted_cells']==0)
        src=tmp/'graph.json';src.write_text(json.dumps(dict(nodes=['a','b'],edges=[['a','b']],facts=[dict(node='b',source='observation',fact='known',revision=0,sign=1)])))
        studio.operate('import',packet=str(src))
        change=tmp/'change.json';change.write_text(json.dumps(dict(action='register',name='x',revision=1,depends=[],fragment=dict(clues=[['a','m','2','survey',1]],rules=[],operators={}))))
        studio.operate('c3-change',path=str(change))
        goal=tmp/'goal.json';packet=dict(goal='a',refs=['x'],clues=[],rules=[],operators={},budget=20000)
        goal.write_text(json.dumps(packet))
        def execute(n):
            return studio.operate('goal',path=str(goal),target=str(tmp/f'out{n}.json'))
        r=execute(1);r2=execute(2)
        check('direct_default',r['value']=='2' and r2['c3']['tier']=='direct' and r2['c3']['warm_bytes']==0)
        packet['cache_mode']='adaptive';goal.write_text(json.dumps(packet))
        execute(3);execute(4)
        check('adaptive_opt_in',execute(5)['c3']['tier']=='hot')
        backup=tmp/'profile.zip';manifest=studio.operate('profile-export',archive=str(backup))
        check('combined_members',set(manifest['members'])=={'graph.zip','cognitive-memory.db'})
        check('no_overwrite_export',refused(lambda:studio.operate('profile-export',archive=str(backup))))
        check('no_overwrite_restore',refused(lambda:studio.operate('profile-restore',archive=str(backup))))
        studio.HOME=tmp/'restored';studio.operate('profile-restore',archive=str(backup))
        check('restored_graph',studio.operate('ask',seed=['a'],fact='known',word=None,limit=10000)['status']=='supported')
        check('restored_C3',execute(6)['value']=='2' and execute(7)['c3']['dependencies']['x'][0]==1)
        # Tampered data is refused before a fresh profile can be published.
        badzip=tmp/'tampered.zip'
        with zipfile.ZipFile(backup) as original,zipfile.ZipFile(badzip,'w') as bad:
            for n in original.namelist():
                body=original.read(n)
                if n=='cognitive-memory.db':body=body[:-1]+bytes([body[-1]^1])
                bad.writestr(n,body)
        studio.HOME=tmp/'bad'
        check('tamper_refused',refused(lambda:studio.operate('profile-restore',archive=str(badzip))) and not studio.HOME.exists())
        escape=tmp/'escape.zip'
        with zipfile.ZipFile(escape,'w') as z:z.writestr('../outside','no');z.writestr('manifest.json','{}')
        check('traversal_refused',refused(lambda:studio.operate('profile-restore',archive=str(escape))) and not (tmp/'outside').exists())
    return dict(status='PASS',checks=checks,scope='source replay validation, default direct, combined fresh-profile backup/restore; no Windows/physical qualification',head=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'),source_sha256={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ('unified_converter.py','studio.py','profile_backup.py')})
if __name__=='__main__':
    try:out=run()
    except Exception as e:
        print(json.dumps(dict(status='FAIL',checks=checks,error=repr(e),head=os.getenv('GITHUB_SHA'),run=os.getenv('GITHUB_RUN_ID'))));raise
    print(json.dumps(out,indent=2))

"""BCE MB2: one owner-selected physical observation, using unchanged MB1/COG005.
No automatic native/model operation, installation, download, retry or upload.
"""
import argparse
import hashlib
import json
import os
import platform
import struct
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PARENT = 'c2001a310e371d8bad936ff2447cc90d0dcfe2ac'
ENGINE = 'ad91342a74b87eda0cc9df2a3be487fee9cb6ab3880238b29513288a3a8feea6'
PINS = {
    'mb1_bootstrap.py':'7b3e2983578bc437497261d5f11580c04d8dca4b6b573b7025b6ce7f624f5d63',
    'mb1_dashboard.py':'aba9cda960c30d3e3101c37bc956100e80ceb5bba481add9f3070986043c0399',
    'mb1_worker.py':'e601d959d2e972633a8302f61f7d272349ac4d115d9e183f5e9258aa59938213',
}
EXPECTED = [['current2','bus_a','?v'],['current2','bus_zero','?v'],['current2','bus_a','?v']]


def need(ok, msg):
    if not ok: raise ValueError(msg)


def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def ordinary(p):
    return not p.is_symlink() and not getattr(p,'is_junction',lambda:False)()


def load(root, rel, hashes):
    p = root.joinpath(*rel.split('/'))
    need(p.is_relative_to(root) and all(ordinary(x) for x in (p,*p.parents) if x.is_relative_to(root)), 'linked report')
    need(p.is_file() and p.stat().st_size <= 4*1024**2, 'missing/oversized report')
    raw = p.read_bytes(); need(len(raw)<=4*1024**2,'report size')
    obj = json.loads(raw); need(type(obj) is dict,'report shape')
    hashes[rel] = hashlib.sha256(raw).hexdigest()
    return obj


def nums(obj, keys):
    return {k:obj.get(k) if type(obj.get(k)) in (int,float) and 0<=obj[k]<10**18 else None for k in keys}


def one_job(base, holder):
    class QualificationJob(base):
        def __init__(self,*args):
            super().__init__(*args); self.attempted=False; holder.append(self)
        def start(self,mode):
            with self.lock:
                need(mode in ('1','2'),'MB2 only allows the synthetic qualification fixture')
                need(not self.attempted,'Single MB2 attempt already selected; no replay')
                need(self.snapshot['can_run'],'Dependency or resource preflight HOLD')
                self.attempted=True
                return super().start(mode)
        def state(self):
            with self.lock:
                return {**super().state(),'qualification_attempted':self.attempted}
    return QualificationJob


def collect(work, job, render, report):
    hashes=report['report_sha256']; stage=load(work,'stage-result.json',hashes)
    need(stage.get('status')=='SOURCE_STAGED' and stage.get('files')==351 and
         stage.get('manifest_blob')=='83478c285234a055728d36708e2c4bf5a1357840' and
         stage.get('engine_sha256')==ENGINE,'stage receipt')
    report['stage']='SOURCE_STAGED_RECORDED'
    h=load(work,'hardware-preflight.json',hashes)
    report['hardware']={'cpu_logical':h.get('cpu_logical'),'sample_global':nums(h['sample'],('ram','ram_total','commit','storage')),
                        'gpu_inventory':h.get('gpu',{}).get('devices',[]),'gpu_engine_budget_bytes':None,
                        'sqlite':h.get('sqlite'),'crt':h.get('crt'),'can_run':h.get('can_run') is True,
                        'scope':'global inventory only; no GPU/VRAM/SSD allocation proof'}
    if not job or not job.attempted:
        report['status']='HOLD_NO_OPERATION'; return
    state=job.state(); report['selected_mode']=job.mode
    if state['busy'] or state['status']!='COMPLETE' or job.mode not in ('1','2'):
        report['status']='HOLD_OPERATION_INCOMPLETE'; return
    run=job.path; need(run.parent==work and run.name.startswith('run-'),'run scope')
    p=load(run,'product-result.json',hashes)
    need(p.get('engine_sha256')==ENGINE and p.get('native')=='PASS_NATIVE_LINK','native link not verified')
    route=[x for x in p.get('dispatch',[]) if x.get('backend')=='native-cpu']
    need(len(route)==1 and route[0].get('status')=='DISPATCHED' and route[0].get('device')=='CPU' and route[0].get('attempts')==1,'native route receipt')
    n=load(run, 'native/result.json' if job.mode=='1' else 'paired/native/result.json',hashes)
    need(n.get('status')=='PASS_NATIVE_LINK' and n.get('binding',{}).get('engine_sha256')==ENGINE,'native evidence identity')
    answers=render(n,EXPECTED)
    need([a['status'] for a in answers]==['OK','UNKNOWN','OK'] and
         [a['values'] for a in answers]==[['8'],[],['8']] and
         [a['verified'] for a in answers]==[True,False,True],'unexpected native answers')
    report.update(native='OBSERVED_VERIFIED_FIXTURE',answers=answers,
                  native_cost=nums(n['cost'],('native_sessions','logical_goals','unique_goals','native_work','compile_work','wall_ms')),
                  native_proof={'binding':n['binding'],'packet':n['context']['result_packet'],'evidence':n['evidence']},
                  resource_route='OBSERVED_CPU_DISPATCH',resource_samples=[nums(s,('ram','ram_total','commit','storage')) for s in p.get('samples',[])])
    if job.mode=='1':
        need(p.get('status')=='PASS_DETERMINISTIC_FIXTURE' and p.get('model_calls')==0,'deterministic scope')
        report.update(status='DETERMINISTIC_OBSERVATION_RECORDED',llm='NOT_RUN',model_calls=0)
        return
    pair=load(run,'paired/result.json',hashes)
    need(p.get('status')=='PAIRED_OBSERVATION_COMPLETE' and pair.get('status')=='PAIRED_OBSERVATION_COMPLETE' and
         pair.get('native')=='PASS_NATIVE_LINK' and pair.get('model_attempts')==p.get('model_calls')==2,'paired observation incomplete')
    mr=p.get('model_dispatch',[])
    need(len(mr)==2 and all(r.get('status')=='DISPATCHED' and r.get('device')=='CPU' and r.get('attempts')==1 for r in mr),'model dispatch receipts')
    identity=pair.get('model_identity',{}); digest=identity.get('gguf_sha256')
    need(type(digest) is str and len(digest)==64 and all(x in '0123456789abcdef' for x in digest),'model identity declaration')
    c,b=pair['cognitive'],pair['baseline']; need(c.get('answers')==answers and c.get('correct') is True,'paired native mismatch')
    report.update(status='PAIRED_OBSERVATION_RECORDED',llm='OBSERVED_LOCAL_MODEL_OWNER_DECLARED',model_calls=2,
                  model_identity={'gguf_sha256':digest,'context':nums(identity,('context',))['context'],'origin':'owner-declared; not weight attestation'},
                  cognitive={'cost':nums(c['cost'],('prompt_tokens','completion_tokens','total_tokens','wall_ms')),
                             **nums(c,('compute_wall_ms','approval_wall_ms','end_to_end_wall_ms'))},
                  baseline={'cost':nums(b['cost'],('prompt_tokens','completion_tokens','total_tokens','wall_ms')),
                            'schema_valid':b.get('schema_valid') is True,'correct':b.get('correct') is True,**nums(b,('wall_ms',))})


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--source',type=Path); ap.add_argument('--no-browser',action='store_true'); a=ap.parse_args()
    need(os.name=='nt' and sys.version_info>=(3,12) and struct.calcsize('P')==8 and platform.machine().lower() in ('amd64','x86_64'),'Windows x64 Python 3.12+ required')
    parent=Path.home()/'BCE-Cognitive-Reports'; parent.mkdir(exist_ok=True)
    need(ordinary(parent),'linked report root'); parent=parent.resolve()
    for p in (HERE.resolve(),(Path.home()/'AppData/Local/BCEStudio').resolve()):
        need(not parent.is_relative_to(p) and not p.is_relative_to(parent),'report root overlap')
    out=Path(tempfile.mkdtemp(prefix='MB2-',dir=parent)); print('MB2 shareable summary:',out/'MB2-report.json',flush=True)
    report={'format':'bce-mb2-observation-v1','parent':PARENT,'engine_sha256':ENGINE,'host':platform.system(),'python':platform.python_version(),
            'status':'HOLD','stage':'NOT_RUN','native':'NOT_RUN','llm':'NOT_RUN','gpu_vram_ssd':'NOT_RUN','independent':'HOLD',
            'report_sha256':{},'automatic_retry':False,'scope':'owner-run observation; no independent qualification'}
    holder=[]
    try:
        for name,pin in PINS.items(): need(ordinary(HERE/name) and sha(HERE/name)==pin,'MB1 source changed')
        import mb1_bootstrap as B
        cog,engine,work=B.prepare(B.source_choice(a.source),HERE/'candidate-raca.exe')
        report['stage']='SOURCE_STAGED_RECORDED'
        import mb1_dashboard as D
        cls=one_job(D.Job,holder)
        html=D.HTML.replace('MB1 · offline · candidat experimental','MB2 · calificare fizică · o singură execuție').replace('<button data-mode="3">Interogare memorie</button>','')
        js=D.JS.replace('current.busy||!snapshot.can_run','current.busy||current.qualification_attempted||!snapshot.can_run')
        need(html!=D.HTML and js!=D.JS,'MB1 dashboard anchors changed')
        with patch.object(D,'Job',cls),patch.object(D,'HTML',html),patch.object(D,'JS',js): D.serve(cog,engine,work,a.no_browser)
        import cog003_converter as C
        collect(work,holder[0] if holder else None,C.render,report)
        need(sha(engine)==ENGINE,'staged engine changed')
    except (Exception,KeyboardInterrupt) as exc:
        report.update(status='HOLD',error_type=type(exc).__name__)
        print('HOLD:',str(exc)[:500],flush=True)
    finally:
        with (out/'MB2-report.json').open('x',encoding='utf-8') as f: json.dump(report,f,indent=2,allow_nan=False)
        print('Review and send only:',out/'MB2-report.json',flush=True)
    return 0 if report['status'] in ('DETERMINISTIC_OBSERVATION_RECORDED','PAIRED_OBSERVATION_RECORDED') else 2


if __name__=='__main__':
    try: raise SystemExit(main())
    except (ValueError,OSError) as exc:
        print('HOLD:',str(exc)[:400]); raise SystemExit(2)

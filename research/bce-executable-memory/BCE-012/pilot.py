"""Actual model experiment. Runs ONLY against an operator-started local llama-server.
Synthetic tasks; no private data. Every row printed immediately, failures retained.
"""
import argparse, json, os, platform, re, statistics, subprocess, tempfile, time
from pathlib import Path
import bridge as B
from test_bridge import CASES, ENT, SC, seed
DOCS=['Circuit c1 has voltage 30 V.','Circuit c1 has resistance 5 ohms.','Current (I) equals voltage divided by resistance.','Power (P) equals voltage times current.','Directed edge from a to b.','Directed edge from b to c.','Reachability means one or more directed edges, including through intermediate nodes.']
# Keyword expansion, not target answers. Retrieve deterministic top-k by overlap.
ALIAS={'puterea':'power','curentul':'current','tensiunea':'voltage','rezistenta':'resistance','ajunge':'reachability','reach':'reachability','watts':'power','circuitului':'circuit'}
def words(s):return {ALIAS.get(t,t) for t in re.findall(r'[a-z0-9_]+',B.norm(s)) if t not in {'the','a','of','is','can','what','care','este','lui','la','poate','to','from','has'}}
def retrieve(q,k=4):
    ts=words(q);ordered=sorted(range(len(DOCS)),key=lambda i:(-len(ts&words(DOCS[i])),i));return [DOCS[i] for i in ordered[:k]]
def peak(pid):
    if not pid:return None
    if os.name=='posix':
        try:return int(re.search(r'^VmHWM:\s+(\d+)',Path(f'/proc/{pid}/status').read_text(),re.M)[1])*1024
        except (OSError,TypeError,ValueError):return None
    try:
        import ctypes as c
        class Counters(c.Structure):_fields_=[('cb',c.c_ulong),('PageFaultCount',c.c_ulong)]+[(s,c.c_size_t) for s in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        k=c.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=c.c_void_p;k.OpenProcess.argtypes=[c.c_ulong,c.c_int,c.c_ulong];k.CloseHandle.argtypes=[c.c_void_p];p=k.OpenProcess(0x1010,0,pid)
        if not p:return None
        try:
            x=Counters();x.cb=c.sizeof(x);f=c.WinDLL('psapi').GetProcessMemoryInfo;f.argtypes=[c.c_void_p,c.POINTER(Counters),c.c_ulong];return int(x.PeakWorkingSetSize) if f(p,c.byref(x),x.cb) else None
        finally:k.CloseHandle(p)
    except (OSError,AttributeError):return None

def main():
    p=argparse.ArgumentParser();p.add_argument('exe');p.add_argument('--port',type=int,required=True);p.add_argument('--model',default='local');p.add_argument('--model-pid',type=int);p.add_argument('--case-count',type=int,default=4,choices=range(1,9));p.add_argument('--seconds',type=int,default=400);a=p.parse_args();start=time.monotonic();llm=B.Llama(a.port,a.model,timeout=45);rows=[];cases=[CASES[i] for i in [0,2,6,1,3,4,5,7]][:a.case_count]
    print('BCE_PILOT_START',B.canon({'host':platform.platform(),'model_alias':a.model,'cases':len(cases),'planned_arms':['llm_only','rag_lexical','llm_full_context','llm_bce','bce_direct'],'scope':'synthetic pilot; no model-provided evidence counted as proof','model_pid':a.model_pid}),flush=True)
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'pilot.db';seed(Path(a.exe).resolve(),db);n=B.Native(a.exe,db,SC,ENT);before=B.sha(db.read_bytes())
        for ix,(q,g,gold) in enumerate(cases):
            # Rotate arms to reduce fixed-order advantage; no hidden gold in prompts.
            arms=['llm_only','rag_lexical','llm_full_context','llm_bce','bce_direct'];arms=arms[ix%len(arms):]+arms[:ix%len(arms)]
            for arm in arms:
                if time.monotonic()-start>a.seconds:break
                t=time.monotonic();i=len(llm.calls);answer=None;reason=None;verified=False;status='HOLD';docs=[]
                try:
                    if arm in ('llm_bce','bce_direct'):
                        v=B.bridge(q,n,llm if arm=='llm_bce' else None);answer=v['answer'];verified=v['verified'];status=v['status'];reason=v.get('reason')
                    else:
                        docs=retrieve(q) if arm=='rag_lexical' else DOCS if arm=='llm_full_context' else []
                        instruction='Answer only in JSON {"answer":"..."}. For a quantity return exact number (no units). For reachability return YES if derivable; otherwise UNKNOWN. Missing facts mean UNKNOWN. Use only supplied context, never invent fixture facts.'
                        text=q+'\nContext:\n'+'\n'.join(docs);answer=B.answer_text(llm.call(instruction,text,B.ANSWER_SCHEMA));status='MODEL_UNVERIFIED'
                except (B.Rejected,ValueError,OSError,KeyError,TypeError) as e:reason=str(e)
                calls=llm.calls[i:];usage=[x['usage'] for x in calls];tokens=sum(x['total_tokens'] for x in usage) if usage and all(x is not None for x in usage) else (0 if not calls else None)
                r={'case':ix,'question':q,'gold':gold,'arm':arm,'answer':answer,'correct':answer==gold,'verified':verified,'status':status,'reason':reason,'elapsed_ms':(time.monotonic()-t)*1000,'tokens':tokens,'calls':calls,'retrieved_docs':docs,'model_peak_process_bytes':peak(a.model_pid),'bridge_peak_process_bytes':peak(os.getpid()),'vram_bytes':None};rows.append(r);print('BCE_PILOT_ROW',B.canon(r),flush=True)
        assert B.sha(db.read_bytes())==before
    summary={}
    for arm in ['llm_only','rag_lexical','llm_full_context','llm_bce','bce_direct']:
        rr=[r for r in rows if r['arm']==arm];summary[arm]={'attempted':len(rr),'correct':sum(r['correct'] for r in rr),'verified':sum(r['verified'] for r in rr),'incorrect_verified':sum(r['verified'] and not r['correct'] for r in rr),'abstentions':sum(r['answer'] is None for r in rr),'tokens':sum(r['tokens'] for r in rr) if rr and all(r['tokens'] is not None for r in rr) else None,'median_ms':statistics.median(r['elapsed_ms'] for r in rr) if rr else None}
    print('BCE_PILOT_SUMMARY',B.canon({'complete':len(rows)==len(cases)*5,'rows':len(rows),'expected_rows':len(cases)*5,'summary':summary,'model_peak_process_bytes':peak(a.model_pid),'vram_bytes':None,'note':'cumulative process peak, not per-arm increment or aggregate; CPU-only hosted pilot; no GPU measurement'}),flush=True)
if __name__=='__main__':main()

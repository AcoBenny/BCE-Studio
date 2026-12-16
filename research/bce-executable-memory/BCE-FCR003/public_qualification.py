"""Author-only deterministic public development fixtures. No model or CI."""
import copy
import hashlib
import itertools
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import tempfile
import time
import compiler, custodian, verifier, wir

HERE=Path(__file__).resolve().parent
E=HERE/"evidence"
def save(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(wir.canonical(obj))
def timed_proc(script,files,inputs):
    # No oracle/source file supplied to replay, no oracle fed to extractor.
    with tempfile.TemporaryDirectory(prefix="fcr003-public-") as tmp:
        tmp=Path(tmp)
        for f in files:shutil.copyfile(HERE/f,tmp/f)
        for name,obj in inputs.items():save(tmp/name,obj)
        start=time.perf_counter()
        env={"PATH":os.environ.get("PATH",""),"PYTHONDONTWRITEBYTECODE":"1","PYTHONNOUSERSITE":"1"}
        p=subprocess.run([sys.executable,"-S","-B",script],cwd=tmp,env=env,capture_output=True,timeout=120)
        elapsed=time.perf_counter()-start
        if p.returncode:raise RuntimeError(f"{script} exit {p.returncode}: {p.stderr.decode()[:500]}")
        return json.loads(p.stdout),elapsed

def causal(s,T):
    """Exact fixture natural active gate groups, knockout/restore, dead donor.
    This is synthetic integer reference algebra, not neural LLM inference."""
    raw=[]
    for i,j in itertools.product(range(8),range(4)):
        x=verifier.one(8,i)+verifier.one(4,j)
        h=[max(0,k) for k in verifier.affine(s["gate_weights"],s["gate_bias"],x)]
        v=verifier.affine(s["transition_weights"],s["transition_bias"],h)
        active=[k for k,a in enumerate(h) if a and any(r[k] for r in s["transition_weights"])]
        dead=[k for k in range(len(h)) if all(r[k]==0 for r in s["transition_weights"])]
        kn=h.copy()
        for k in active:kn[k]=0
        vk=verifier.affine(s["transition_weights"],s["transition_bias"],kn)
        restored=kn.copy()
        for k in active:restored[k]=h[k]
        vr=verifier.affine(s["transition_weights"],s["transition_bias"],restored)
        placebo=h.copy()
        for k in dead:placebo[k]=0
        vp=verifier.affine(s["transition_weights"],s["transition_bias"],placebo)
        donor=[max(0,k) for k in verifier.affine(s["gate_weights"],s["gate_bias"],verifier.one(8,i)+verifier.one(4,(j+1)%4))]
        vd=verifier.affine(s["transition_weights"],s["transition_bias"],donor)
        expected=verifier.one(8,T[i][j]);expected_d=verifier.one(8,T[i][(j+1)%4])
        ok=v==expected and vk==[0]*8 and vr==v and vp==v and vd==expected_d
        raw.append({"q":i,"symbol":j,"active":active,"dead":dead,"clean":v,"knockout":vk,"restore":vr,"placebo":vp,"donor":vd,"pass":ok})
    return {"passed":sum(x["pass"] for x in raw),"total":len(raw),"rows":raw,"reference_evaluations_per_row":12,
            "note":"six vector calculations including gate and downstream donor; <=384 conservative declared bound"}
def main():
    t0=time.perf_counter();cpu0=time.process_time()
    summary={"schema":"FCR003-PUBLIC-RECEIPT-1","status":"AUTHOR_PUBLIC_DEVELOPMENT_ONLY","blind":False,"independent_review":False,
             "model_inference":False,"model_download":False,"ci":False,"snapshots":{},"paired_controls":{},"negatives":[],
             "protocol_controls_not_run":["real_pretrained","independent_blind_custody","native_ELRAM","G2a","G2b","MCC009"]}
    cached={}
    words=[list(w) for w in custodian.words(custodian.ALPHABET)]
    for family in ("LUT","STRUCT"):
        for variant in ("A","B"):
            s,o=custodian.make_public(family,variant)
            for sym in (False,True):
                z=custodian.symmetry(s) if sym else s
                id=f"{family}_{variant}"+("_PERM" if sym else "")
                t=time.perf_counter();srcsha=wir.digest(z)
                extracted,et=timed_proc("extract_cli.py",["extract_cli.py","compiler.py","wir.py"],
                                       {"source.json":z,"source_manifest.json":{"schema":"FCR003-SOURCE-MANIFEST-1","source_sha256":srcsha}})
                r=extracted["extraction"]
                v0=time.perf_counter();proof=verifier.check(z,r,o);vt=time.perf_counter()-v0
                entry={"source_sha256":srcsha,"source_bytes":len(wir.canonical(z)),"extract_seconds":et,"verify_seconds":vt,
                       "extraction_audit":extracted["audit"],"structural_drafts":r["structural_drafts"],"checker_status":proof["status"],"candidates":{}}
                T=[[verifier.source_step(z,q,j) for j in range(4)] for q in range(8)]
                c=causal(z,T);entry["causal"]={k:v for k,v in c.items() if k!="rows"}
                save(E/f"{id}_source.json",z);save(E/f"{id}_oracle.json",o)
                save(E/f"{id}_extraction.json",r);save(E/f"{id}_proof.json",proof);save(E/f"{id}_causal.json",c)
                for name,artifact in r["candidates"].items():
                    replay,rt=timed_proc("replay.py",["replay.py","wir.py"],
                                         {"bundle.json":artifact["bundle"],"rows.json":words})
                    expected=[custodian.oracle_eval(o,w) for w in words]
                    hits=sum(rr==[w,{"status":"OK","value":e}] for rr,w,e in zip(replay["rows"],words,expected,strict=True))
                    save(E/f"{id}_{name}_replay.json",replay)
                    pr=proof.get("candidates",{}).get(name,{})
                    entry["candidates"][name]={"origin":artifact["origin"],"program_sha256":artifact["sha256"],
                      "bytes":artifact["bytes"],"proof":{k:v for k,v in pr.items() if k!="rows"},
                      "replay":{"passed":hits,"total":len(words),"denied_effects":replay["denied_effects"],"seconds":rt,
                                "rows_sha256":replay["rows_sha256"],"audit":replay["audit"]}}
                entry["total_seconds"]=time.perf_counter()-t;summary["snapshots"][id]=entry
                cached[id]=(z,o,r)
                print(id,proof["status"],{k:(c["replay"]["passed"],c["bytes"]) for k,c in entry["candidates"].items()},flush=True)
        a,oa,ra=cached[f"{family}_A"];b,ob,rb=cached[f"{family}_B"]
        # Compare external semantic state labels (bijective).
        def semantic(o,state,action):
            q=o["output_map"].index(state);return o["output_map"][o["transition"][q][action]]
        dif=sum(semantic(oa,q,j)!=semantic(ob,q,j) for q in oa["outputs"] for j in range(4))
        wd=sum(custodian.oracle_eval(oa,w)!=custodian.oracle_eval(ob,w) for w in words if len(w)>=4)
        summary["paired_controls"][family]={"semantic_transition_differences":dif,"heldout_word_differences":wd,
              "predeclared_minima_pass":dif>=8 and wd>=256,"wrong_A_source_binding":verifier.check(b,ra,oa)["status"],
              "wrong_B_oracle":verifier.check(b,rb,oa)["status"]}
        if not (dif>=8 and wd>=256):summary["negatives"].append(f"{family}: paired predeclared minima failed; do not reseed")
    # Same-shape sham source (actual source B) is valid own function, invalid original A target.
    a,oa,ra=cached["STRUCT_A"];b,ob,rb=cached["LUT_B"]
    summary["sham"]={"own_truth":summary["snapshots"]["LUT_B"]["checker_status"],
                     "original_truth":verifier.check(b,rb,oa)["status"],
                     "wrong_source_receipt":verifier.check(b,ra,oa)["status"]}
    for id,s in summary["snapshots"].items():
        if s["checker_status"]!="AUTHOR_PUBLIC_FIXTURE_PASS":summary["negatives"].append(id+": proof failed")
        if s["causal"]["passed"]!=32:summary["negatives"].append(id+": causal diagnostic failed")
        for name,c in s["candidates"].items():
            if c["replay"]["passed"]!=1365 or c["replay"]["denied_effects"]:summary["negatives"].append(id+name+": replay failure")
    summary["resource"]={"wall_seconds":time.perf_counter()-t0,"parent_cpu_seconds":time.process_time()-cpu0,
            "parent_ru_maxrss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "largest_child_ru_maxrss_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
            "child_user_cpu_seconds":resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime,
            "child_system_cpu_seconds":resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime,
            "source_or_fixture_ram_native":False,"notes":"Linux ru_maxrss peaks are separate, not aggregate concurrent physical admission"}
    summary["blind_template"]=custodian.prepare_blind_template()
    save(E/"public_summary.json",summary)
    print("NEGATIVES",summary["negatives"],"RESOURCE",summary["resource"],flush=True)
    return 0 if not summary["negatives"] else 1
if __name__=="__main__":raise SystemExit(main())

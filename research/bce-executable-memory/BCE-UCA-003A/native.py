"""Native BCE qualification of accepted factual associations. No model or oracle labels in lowering."""
import hashlib,json,resource,shutil,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-UCA-002B'))
import qualify as B
B.SC={"capital":["obj","obj"],"ask":["obj","obj"],"answer":["obj","obj"]}
def main():
 a=json.loads((HERE/"accepted.json").read_text());facts=a["facts"]
 if not facts:
  print("UCA003A_NATIVE "+B.canon({"status":"HOLD_NO_ACCEPTED_FACTS","programs_not_lowered":a["programs"]}));return
 exe=Path(sys.argv[1]).resolve();rep={"engine_sha256":B.digest(exe),"cases":[],"programs_not_lowered":a["programs"]}
 bodies=[B.C.fact("capital",k.lower(),v.lower()) for k,v in sorted(facts.items())]
 bodies.append(B.C.rule(["answer","?req","?city"],[["ask","?req","?country"],["capital","?country","?city"]]))
 with tempfile.TemporaryDirectory(prefix="uca003a-") as td:
  root=Path(td);base=root/"base.db"
  rows,m=B.run(exe,base,B.additions(bodies)+[B.req("snapshot")],True);snap=rows[-1]
  B.ck("canonical",len(snap["cells"])==len(bodies) and all(r["body"]==b and r["id"]==B.C.digest(b) and r["active"] for r,b in zip(snap["cells"],bodies)))
  h=B.digest(base);read,_=B.run(exe,base,[B.req("snapshot")]+[B.req("inspect",id=r["id"]) for r in rows[:-1]])
  B.ck("restart",read[0]==snap and B.digest(base)==h)
  for row,ins in zip(snap["cells"],read[1:]):
   B.ck("address",ins["address"]==B.address(row["slot"]));B.ck("identity",ins["id"]==row["id"] and ins["body"]==row["body"])
  rep["seed"]={"cells":len(bodies),"body_bytes":sum(len(B.canon(b).encode()) for b in bodies),"db_bytes":base.stat().st_size,"import":m}
  for i,(country,city) in enumerate(list(sorted(facts.items()))+[("unknown","")]):
   d=root/f"case{i}";d.mkdir();db=d/"case.db";shutil.copyfile(base,db)
   _,setup=B.run(exe,db,B.additions([B.C.fact("ask","req",country.lower())]),True)
   record={"country":country,"city":city,"setup":setup}
   for route in ("horn","tree"):
    before=B.digest(db);(r,),m=B.run(exe,db,[B.req("query",goal=["answer","req","?v"],route=route,trace=True,budget=1000000)])
    B.ck("read_unchanged",B.digest(db)==before)
    if city:
     B.ck("result",r["status"]=="OK" and r["matches"]==[["answer","req",city.lower()]],r)
     B.ck("spark",any(e["event"]=="spark" and e.get("atom")==r["matches"][0] for e in r["events"]))
     B.ck("tree",route!="tree" or any(e["event"]=="clue" for e in r["events"]))
     cp=d/"proof-copy.db";shutil.copyfile(db,cp);c=B.C.Runtime(cp,B.SC)
     try:B.ck("proof",B.C.proof_check(c,r),r["proof"])
     finally:c.close()
     cp.unlink()
    else:B.ck("unknown",r["status"]=="UNKNOWN" and not r["matches"] and not r["proof"])
    record[route]=m
   rep["cases"].append(record)
  B.ck("base_unchanged",B.digest(base)==h)
  # Contradictory fact in disposable copy; consumer must deny two answers.
  country,city=next(iter(facts.items()));d=root/"conflict";d.mkdir();db=d/"case.db";shutil.copyfile(base,db)
  B.run(exe,db,B.additions([B.C.fact("ask","req",country.lower()),B.C.fact("capital",country.lower(),"othercity")]),True)
  (r,),_=B.run(exe,db,[B.req("query",goal=["answer","req","?v"],route="tree",trace=True,budget=1000000)])
  B.ck("ambiguity_refused",not(r["status"]=="OK" and len(r["matches"])==1));rep["ambiguity"]={"status":r["status"],"matches":r["matches"]}
  (r,),_=B.run(exe,db,[B.req("query",goal=["answer","req","?v"],route="tree",trace=True,budget=1)])
  B.ck("budget_hold",r["status"]=="HOLD" and not r["matches"] and not r["proof"])
 rep.update(status="PASS_SCOPED_NATIVE_FACT_RECALL",checks=dict(B.COUNTS),total=sum(B.COUNTS.values()),harness_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 print("UCA003A_NATIVE "+B.canon(rep),flush=True)
if __name__=="__main__":main()

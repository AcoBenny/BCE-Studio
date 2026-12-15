"""Fresh standard-library autonomous evaluation of the accepted scope."""
import hashlib,json,resource,sys,time
from pathlib import Path
R=Path(__file__).resolve().parent
def calc(op,x):
 a,b,c=x[:3]
 if op=="first":return a
 if op=="second":return b
 if op=="last":return c
 if op=="plus1":return c+1
 if op=="minus1":return c-1
 if op=="plus2":return c+2
 if op=="minus2":return c-2
 if op=="linear":return 2*c-b
 if op=="zero":return 0
 if op=="select":return (a,b)[c]
 if op=="reverse":return (b,a)[c]
 if op=="indirect":return (a,b)[x[3+c]]
 if op=="indirect_reverse":return (b,a)[x[3+c]]
 raise ValueError("unsupported operation")
def evaluate(a,r):
 if r["task"]=="fact":return a["facts"].get(r.get("country"))
 op=a["programs"].get(r["task"])
 if op is None:return None
 x=r["x"]
 if len(x)<3 or any(type(v)!=int or not 0<=v<20 for v in x):return None
 if r["task"] in ("lookup","compose") and x[2] not in (0,1):return None
 if r["task"]=="compose" and (len(x)!=5 or any(v not in (0,1) for v in x[3:])):return None
 y=calc(op,x)
 return str(y) if 0<=y<20 else None
def main():
 t=time.perf_counter();a=json.loads((R/"accepted.json").read_text());rows=json.loads((R/"fixtures.json").read_text());test=[r for r in rows if r["phase"]=="test"]
 ans=[evaluate(a,r) for r in test]
 assert all(y is None or y==r["oracle"] for y,r in zip(ans,test))
 assert evaluate(a,{"task":"fact","country":"unknown"}) is None
 assert evaluate(a,{"task":"unsupported"}) is None
 assert not any(n in sys.modules for n in ("torch","transformers","numpy"))
 print("UCA003A_AUTONOMOUS "+json.dumps({"rows":len(test),"accepted":sum(y is not None for y in ans),"correct":sum(y==r["oracle"] for y,r in zip(ans,test)),"abstain":sum(y is None for y in ans),"wall_ms":(time.perf_counter()-t)*1000,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"artifact_sha256":hashlib.sha256((R/"accepted.json").read_bytes()).hexdigest(),"answers_sha256":hashlib.sha256(json.dumps(ans).encode()).hexdigest(),"unknown_refused":True,"neural_imports":False},sort_keys=True,separators=(",",":")),flush=True)
if __name__=="__main__":main()

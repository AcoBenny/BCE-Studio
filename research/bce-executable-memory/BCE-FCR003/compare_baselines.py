"""Public matched semantic workload; observation-only B never receives weights."""
from pathlib import Path
import itertools,json,time,resource
import verifier,wir
E=Path(__file__).parent/"evidence"

def load(name):return json.loads((E/name).read_bytes())
def learn(observations):
    # The source interface exposes a label for each finite word, not tensors.
    # Treat output as state only when observed successor transitions agree.
    seen={tuple(w):y for w,y in observations}; transitions={}; conflict=[]
    for w,y in seen.items():
        if not w:continue
        k=(seen[w[:-1]],w[-1])
        if k in transitions and transitions[k]!=y:conflict.append([list(k),transitions[k],y])
        transitions[k]=y
    return seen[()],transitions,conflict
def pred(start,trans,w):
    q=start
    for a in w:
        if (q,a) not in trans:return None
        q=trans[q,a]
    return q
def main():
    summary={}
    for id in ("LUT_A","LUT_B","STRUCT_A","STRUCT_B"):
        s=load(id+"_source.json");o=load(id+"_oracle.json")
        words=[list(w) for k in range(6) for w in itertools.product(s["alphabet"],repeat=k)]
        t=time.perf_counter();obs=[]
        for w in words[:85]:
            q=s["initial"]
            for a in w:q=verifier.source_step(s,q,s["alphabet"].index(a))
            obs.append([w,verifier.source_output(s,q)])
        start,table,conflict=learn(obs);acq=time.perf_counter()-t
        t=time.perf_counter();p=[pred(start,table,w) for w in words];replay=time.perf_counter()-t
        # Direct weight-derived reference table; independent of WIR interpreter.
        t=time.perf_counter();T=[[verifier.source_step(s,q,a) for a in range(4)] for q in range(8)]
        O=[verifier.source_output(s,q) for q in range(8)];dt_acq=time.perf_counter()-t
        t=time.perf_counter();d=[verifier.eval_word(T,O,s["initial"],[s["alphabet"].index(a) for a in w]) for w in words];dt_replay=time.perf_counter()-t
        expected=[verifier.eval_word(o["transition"],o["output_map"],o["initial"],[s["alphabet"].index(a) for a in w]) for w in words]
        # Fixed model-free constant: first public enum, no observation.
        i=[s["outputs"][0]]*len(words)
        def counts(x):return {"correct":sum(a==b for a,b in zip(x,expected)),"total":len(expected),"heldout_correct":sum(a==b for a,b in zip(x[85:],expected[85:])),"heldout_total":1280,"abstain":sum(a is None for a in x)}
        summary[id]={"B":{**counts(p),"query_count":len(obs),"observed_transitions":len(table),"conflicts":conflict,"acquire_seconds":acq,"replay_seconds":replay,
                          "representation_bytes":len(wir.canonical({"initial":start,"transitions":[[list(k),v] for k,v in sorted(table.items())]}))},
                     "direct_table":{**counts(d),"acquire_seconds":dt_acq,"replay_seconds":dt_replay,
                                     "representation_bytes":len(wir.canonical({"initial":s["initial"],"T":T,"O":O}))},
                     "input_only_fixed_constant":counts(i),"artifact_scope":"public_fixture_matched_semantics_not_equal_method_cost"}
        (E/(id+"_baselines_raw.json")).write_bytes(wir.canonical({"discovery_observations":obs,"rows":[[w,g,b,v,c] for w,g,b,v,c in zip(words,expected,p,d,i)]}))
    (E/"baselines_summary.json").write_bytes(wir.canonical(summary))
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()

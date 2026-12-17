"""C17 paired evidence aggregation. Read-only; no inference or dependency on NumPy."""
import math
ROUTES=('baseline','low_memory','forced_cache','auto')
TIERS=('tiny','scale')
WORK=(('ab',3),('a',8),('ab a',8))
PROMPTS=((1,8),(1,6),(1,8,6))
WIDTH=10
THRESHOLD=2e-5
STOP={'TOKEN_LIMIT','CONTEXT_LIMIT','EOS','UNSUPPORTED_SPECIAL','UNSUPPORTED_PIECE','CANCELLED'}
SPECIAL={'EOS','UNSUPPORTED_SPECIAL','UNSUPPORTED_PIECE'}
def require(ok,code):
    if not ok:raise ValueError(code)
def rows(run):
    result=run['results']
    require(type(result) is list and len(result)==len(WORK),'request cardinality')
    require(tuple(tuple(r['prompt_ids']) for r in result)==PROMPTS,'request identity/order')
    for r,(_,limit) in zip(result,WORK):
        selected,emitted=r['selected_ids'],r['generated_ids']
        require(type(selected) is list and type(emitted) is list and all(type(x) is int and 0<=x<WIDTH for x in selected+emitted),'token IDs')
        require(emitted==selected[:len(emitted)] and len(selected)<=limit,'selection limit/prefix')
        stop=r['stop_reason'];require(stop in STOP,'stop reason')
        require(len(selected)-len(emitted)==int(stop in SPECIAL),'selection/emission denominator')
        logits=r['logits']
        require(type(logits) is list and len(logits)==len(selected),'logit row count')
        require(all(type(row) is list and len(row)==WIDTH and all(type(x) in (float,int) and math.isfinite(x) for x in row) for row in logits),'logit shape/finite')
    return result
def compare(ref,got):
    a,b=rows(ref),rows(got);selected=emitted=special=logits=0;worst=0.
    for x,y in zip(a,b):
        for k in ('prompt_ids','selected_ids','generated_ids','text','stop_reason','kv_positions'):
            require(x[k]==y[k],'pair divergence: '+k)
        for u,v in zip(x['logits'],y['logits']):
            worst=max(worst,max(abs(j-k) for j,k in zip(u,v)));logits+=len(u)
        selected+=len(x['selected_ids']);emitted+=len(x['generated_ids']);special+=int(x['stop_reason'] in SPECIAL)
        require(y['resources']['estimated_array_envelope_bytes']<=y['resources']['budget_bytes'],'array budget')
    require(worst<=THRESHOLD,'logit tolerance')
    return dict(exact_selected_ids=selected,selected_pairs=selected,emissions_per_variant=emitted,special_stops=special,logits_compared=logits,max_abs_logit_delta=worst,request_pairs=len(a))
def tier_comparisons(runs):
    require(type(runs) is list and tuple(r['route'] for r in runs)==ROUTES,'route lineup')
    return [compare(runs[0],r) for r in runs[1:]]
def aggregate(report):
    require(tuple(tuple(x) for x in report['workload'])==WORK and report['threshold']==THRESHOLD,'protocol mismatch')
    tiers=report['tiers'];require(tuple(t['tier'] for t in tiers)==TIERS,'tier lineup')
    all_rows=[]
    for tier in tiers:
        comparisons=tier_comparisons(tier['runs'])
        for r,v in zip(tier['runs'][1:],comparisons):
            if 'comparison' in r:
                require(all(k in v and v[k]==x for k,x in r['comparison'].items()),'archived comparison mismatch')
            all_rows.append(v)
    totals={k:sum(r[k] for r in all_rows) for k in ('selected_pairs','emissions_per_variant','special_stops','logits_compared','request_pairs')}
    totals['max_abs_logit_delta']=max(x['max_abs_logit_delta'] for x in all_rows)
    totals['tier_policy_pairs']=len(all_rows)
    return totals

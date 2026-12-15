import json, resource, sys, time
from experiment import fit, make, solve, BOOK, SEED, SCENARIOS, COST, MARGIN, observe, winner

POSTINGS={(g,v):tuple(i for i,row in enumerate(BOOK) if row[g]==v) for g in range(8) for v in range(4)}
def indexed(words,lex,w):
    scores=[0]*256;work=0
    for g in range(8):
        v,_=observe(words,g,lex)
        if v is not None:
            # Subtracting w from every candidate is a common offset; update matches only.
            for i in POSTINGS[g,v]:scores[i]+=2*w[g];work+=1
    a,gap=winner(scores,range(256))
    return a if gap>MARGIN else None,work

def run(method):
    lex,w,fitids,testids,p=fit();rows=[r for j,s in enumerate(SCENARIOS) for r in make(testids if s in ('unseen_combo','unseen_alias') else fitids,s,256,SEED+10+j)]
    t=time.perf_counter();answers=[];work=0
    for y,words in rows:
        if method=='indexed':a,b=indexed(words,lex,w);work+=b
        else:r=solve(method,words,lex,w);a=r[0];work+=r[3]+r[4]
        answers.append(a)
    elapsed=time.perf_counter()-t
    result=dict(method=method,n=len(rows),seconds=elapsed,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,correct=sum(a==y for a,(y,w) in zip(answers,rows)),covered=sum(a is not None for a in answers),work_including_scheduler=work)
    if method=='indexed':
        assert answers==[solve('exhaustive',words,lex,w)[0] for _,words in rows];result['parity']=len(rows)
    return result
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))

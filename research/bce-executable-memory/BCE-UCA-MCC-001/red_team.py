"""Focused author checks of MCC equivalence and failure boundaries."""
import collections, json, random
from experiment import BOOK, SEED, cases, learn, solve, mcc

def run():
    rng=random.Random(SEED+100);p=learn(cases(list(range(128)),'noise',2048,SEED+1));checks=collections.Counter()
    for _ in range(1024):
        obs=[(g,rng.randrange(4)) for g in rng.sample(range(8),rng.randrange(1,9))];margin=rng.choice([0,.1,1,3,100]);probs=rng.choice([p,[.75]*8,[.250001]*8,[.99]*8]);expected=solve('grouped',obs,probs,{},margin)[0]
        assert mcc(obs,probs,margin)[0]==expected;checks['margin_equivalence']+=1
        perm=list(obs);rng.shuffle(perm);assert mcc(perm,probs,margin)[0]==expected;checks['permutation']+=1
        assert mcc(obs+[obs[0]]*32,probs,margin)[0]==expected;checks['duplicate_invariance']+=1
        g,v=obs[0];assert mcc(obs+[(g,(v+1)%4)],probs,margin)[0] is None;checks['conflict_refusal']+=1
    assert mcc([],p)[0] is None;checks['empty_refusal']+=1
    # An entire coherent but false codeword cannot be identified as false by internal evidence.
    assert mcc(list(enumerate(BOOK[1])),p)[0]==1;checks['coherent_false_observation_limit']+=1
    return {'checks':dict(checks),'total':sum(checks.values()),'seed':SEED+100,'independent':False}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))

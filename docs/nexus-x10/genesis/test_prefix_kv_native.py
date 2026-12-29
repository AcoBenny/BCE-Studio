import unittest
from prefix_kv_native import snapshot3, NAMES, HELP, CACHED, Ledger3, PLAN, evaluate
from warm_counter_probe import IDLE
from prefix_kv_probe import lcp


def metrics(p=0,c=0,d=0):
    lines=[]
    for name,value in zip(NAMES,(p,c,d)):
        lines.extend(('# HELP '+name+' '+HELP[name],'# TYPE '+name+' counter',f'{name} {value}'))
    for name in IDLE:lines.extend(('# TYPE '+name+' gauge',name+' 0'))
    return ('\n'.join(lines)+'\n').encode()


def row(i,prompt,prior,hits=0):
    label,_,cache=PLAN[i]
    return dict(turn=i+1,label=label,cache_prompt=cache,slot=0,prompt_tokens=prompt,generated_tokens=[9],
                prompt_n=len(prompt)-hits,cache_n=hits,predicted_n=1,common_prefix_bound=lcp(prior,prompt) if prior else 0,
                output_sha256='digest',finish_reason='length',client_first_token_ns=1 if cache else 10,
                turn_end_to_end_ns=2 if cache else 20,prompt_ms=1 if cache else 10,memory={'private_bytes':100})


class ThreeAxisTests(unittest.TestCase):
    def test_exact_native_schema_and_numbers(self):
        self.assertEqual(snapshot3(200,metrics(89,88,4)),(89,88,4))
        self.assertEqual(snapshot3(200,metrics()),(0,0,0))
    def test_missing_cached_and_semantic_drift(self):
        for data in (b'\n'.join(x for x in metrics().splitlines() if CACHED.encode() not in x),metrics().replace(b'Number of prompt tokens reused',b'Number of output tokens reused')):
            with self.assertRaises(ValueError):snapshot3(200,data)
    def test_cached_labels_duplicates_and_type(self):
        for data in (metrics()+f'{CACHED} 0\n'.encode(),metrics().replace(f'# TYPE {CACHED} counter'.encode(),f'# TYPE {CACHED} gauge'.encode()),metrics().replace(f'{CACHED} 0'.encode(),f'{CACHED}{{slot="0"}} 0'.encode())):
            with self.assertRaises(ValueError):snapshot3(200,data)
    def test_bad_cache_count(self):
        for bad in ('-1','1.25','NaN','1025','1 2'):
            with self.assertRaises(ValueError):snapshot3(200,metrics(c=bad))
    def test_idle_mandatory(self):
        for data in (metrics().replace((IDLE[0]+' 0').encode(),(IDLE[0]+' 1').encode()),b'\n'.join(x for x in metrics().splitlines() if IDLE[1].encode() not in x)):
            with self.assertRaises(ValueError):snapshot3(200,data)
    def test_cold_cache_must_zero(self):
        for bad in ((0,1,0),(1,0,0),(0,0,1)):
            with self.assertRaises(ValueError):Ledger3().guard(bad)
    def test_exact_ledger_all_turns(self):
        l=Ledger3();prior=None
        for i,(label,_,cache) in enumerate(PLAN):
            prompt={'P':[1,2,3],'Q':[1,5,3],'R':[8,2,3]}[label]
            hits=min(lcp(prior,prompt),2) if prior and cache else 0
            r=row(i,prompt,prior,hits);l.guard(l.total);l.before_post(l.total)
            expected=tuple(a+b for a,b in zip(l.total,(r['prompt_n'],r['cache_n'],1)))
            l.accept(expected,r);prior=prompt+[9]
        self.assertEqual(l.turn,len(PLAN));self.assertEqual(sum(l.total[:2]),3*len(PLAN));self.assertEqual(l.total[2],len(PLAN))
        with self.assertRaises(ValueError):l.guard(l.total)
    def test_unaccounted_cache_and_replay(self):
        l=Ledger3();l.guard((0,0,0))
        with self.assertRaises(ValueError):l.before_post((0,1,0))
        l.before_post((0,0,0))
        with self.assertRaises(ValueError):l.before_post((0,0,0))
        with self.assertRaises(ValueError):l.accept((3,1,1),row(0,[1,2,3],None))
        self.assertEqual(l.total,(0,0,0));self.assertEqual(l.rows,[])
    def test_outside_prefix_and_cache_off(self):
        l=Ledger3();l.guard(l.total);l.before_post(l.total)
        with self.assertRaises(ValueError):l.accept((2,1,1),row(0,[1,2,3],None,1))
        l.accept((3,0,1),row(0,[1,2,3],None));l.guard(l.total);l.before_post(l.total)
        with self.assertRaises(ValueError):l.accept((5,1,2),row(1,[1,2,3],[1,2,3,9],1))
    def test_first_warm_pair_and_divergence(self):
        rows=[];prior=None
        for i,(label,_,cache) in enumerate(PLAN):
            p={'P':[1,2,3],'Q':[1,5,3],'R':[8,2,3]}[label];n=min(lcp(prior,p),2) if prior and cache else 0
            rows.append(row(i,p,prior,n));prior=p+[9]
        r=evaluate(rows);self.assertEqual([(p['baseline'],p['hit']) for p in r['pairs']],[(2,3),(5,6),(8,9)]);self.assertTrue(r['benefit_demonstrated'])
        rows[2]['memory']['private_bytes']=106;self.assertFalse(evaluate(rows)['benefit_demonstrated'])
        rows[2]['generated_tokens']=[8]
        with self.assertRaises(ValueError):evaluate(rows)
    def test_cold_warm_parity_hold(self):
        rows=[row(i,[1,2,3],None) for i in range(len(PLAN))];rows[0]['output_sha256']='other'
        with self.assertRaises(ValueError):evaluate(rows)

if __name__=='__main__':unittest.main()

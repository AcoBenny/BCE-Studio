import unittest
from prefix_kv_probe import project, evaluate,lcp,token_ids,PLAN,CAP,Tap

class ContractTests(unittest.TestCase):
    def event(self,hits=0,prompt_n=3):
        return [(100,{"stop":False,"content":"x","tokens":[7]}),
                (200,{"stop":True,"content":"","tokens":[],"id_slot":0,"truncated":False,
                      "timings":{"cache_n":hits,"prompt_n":prompt_n,"predicted_n":1,"prompt_ms":1.5,"predicted_ms":2.5}})]
    def receipt(self):
        return dict(completion=dict(response="x",tokens_predicted=1,tokens_evaluated=3,finish_reason="length"),
                    memory=dict(active_processes=1,job_limit_bytes=CAP*1024**2,private_bytes=1024,peak_job_commit_bytes=2048),wall_us=3000)
    def test_exact_native_shape_contract(self):
        r=project(self.event(2,1),10,[1,2,3],True,[1,2,3,7],self.receipt())
        self.assertEqual((r["cache_n"],r["client_first_token_ns"],r["generated_tokens"]),(2,90,[7]))
    def test_missing_slot_or_timing_holds(self):
        for key in ("id_slot","timings","truncated"):
            events=self.event();del events[-1][1][key]
            with self.assertRaises(ValueError):project(events,10,[1,2,3],False,None,self.receipt())
    def test_missing_token_or_multitoken_first_holds(self):
        for ids in ([],[7,8]):
            events=self.event();events[0][1]["tokens"]=ids
            with self.assertRaises(ValueError):project(events,10,[1,2,3],False,None,self.receipt())
    def test_no_reuse_outside_prefix(self):
        events=self.event(2,1)
        for enabled,prior in ((False,[1,2,3]),(True,[1,9,3])):
            with self.assertRaises(ValueError):project(events,10,[1,2,3],enabled,prior,self.receipt())
    def test_counter_and_memory_mismatch_hold(self):
        events=self.event(1,1)
        with self.assertRaises(ValueError):project(events,10,[1,2,3],True,[1,2,3],self.receipt())
        r=self.receipt();r["memory"]["active_processes"]=2
        with self.assertRaises(ValueError):project(self.event(),10,[1,2,3],False,None,r)
    def test_token_types_and_lcp(self):
        self.assertFalse(token_ids([True]));self.assertFalse(token_ids([1.0]));self.assertTrue(token_ids([0,2]))
        self.assertEqual(lcp([1,2,3],[1,2,7]),2)
    def test_tap_frames_same_bytes(self):
        class R:
            def __init__(self):self.lines=iter([b'data: {"tokens":[7],"stop":false}\n',b'\n'])
            def readline(self,*_):return next(self.lines)
        t=Tap(R());self.assertEqual(t.readline(),b'data: {"tokens":[7],"stop":false}\n')
        self.assertEqual(t.readline(),b'\n');self.assertEqual(t.events[0][1]["tokens"],[7])
    def test_evaluate_parity_and_invalidation(self):
        rows=[]
        for i,(label,_,cache) in enumerate(PLAN):
            p={"P":[1,2,3],"Q":[1,9,3],"R":[8,9,3]}[label]
            n=0 if not cache or i in (2,5) else 2
            r=dict(prompt_tokens=p,generated_tokens=[7],output_sha256="hash",finish_reason="length",
                cache_n=n,common_prefix_bound=1 if i in (2,5) else 3,
                client_first_token_ns=1 if i in (1,4,7) else 10,turn_end_to_end_ns=1 if i in (1,4,7) else 10,
                prompt_ms=1,memory={"private_bytes":5})
            rows.append(r)
        self.assertTrue(evaluate(rows)["ttft_gate"])
        rows[1]["generated_tokens"]=[8]
        with self.assertRaises(ValueError):evaluate(rows)

if __name__=="__main__":unittest.main()

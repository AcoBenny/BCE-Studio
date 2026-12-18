"""C21-A delta controls. No model forward/generate: mocks intercept all potential inference."""
import ast,copy,hashlib,json,math,os,shutil,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ENGINE=HERE.parents[1]/'bce-executable-memory/BCE-FCR015'
sys.path[:0]=[str(ENGINE),str(HERE.parent/'c15'),str(HERE.parent/'c13'),str(HERE.parent/'c17')]
from test_decoder import fixture_model
from test_inspector import fixture,meta,tensor,i,u,s,DEFAULT_META
import brain_container as bc,studio_product as sp,llama_decoder as ld,model_inventory as mi,resource_plan as rp,adaptive_decoder as ad,operation_report as op
from conversion_contracts import SourceIdentity,Tensor,Inventory,Request,Decision,BuildTicket,key
from comparison import aggregate

class Completion(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name);self.src=self.root/'tiny.gguf';self.dst=self.root/'tiny.bcebrain'
        fixture_model(self.src,True)
        self.p=sp.Profile(self.root/'profiles','default');self.p.create()
        p=patch.object(sp,'available_ram',return_value=8*1024**3);p.start();self.addCleanup(p.stop)
        p=patch.object(ld.Decoder,'step',side_effect=AssertionError('inference forbidden'));p.start();self.addCleanup(p.stop)
        p=patch.object(ad,'generate',side_effect=AssertionError('inference forbidden'));self.generator=p.start();self.addCleanup(p.stop)
        sp.confirm_rights(self.p,self.src,sp.rights.FIXTURE_SOURCE,sp.rights.CATALOG[sp.rights.FIXTURE_SOURCE]['evidence_digest'],sp.rights.ATTESTATION)
    def prepare(self):return sp.prepare(self.p,self.src,self.dst)
    def test_contract_immutability_and_bounds(self):
        digest='0'*64;a=SourceIdentity('GGUF',3,100,digest)
        with self.assertRaises((AttributeError,TypeError)):a.length=200
        for kwargs in (dict(version=True),dict(version=2),dict(origin='VERIFIED')):
            with self.assertRaises(ValueError):SourceIdentity('GGUF',3,100,digest,**kwargs)
        for axes,elements in (((True,),1),((2,),1),((0,),0)):
            with self.assertRaises(ValueError):Tensor('x',axes,0,20,4,elements)
        for args in ((True,1),(513,1),(1,True),(1,513)):
            with self.assertRaises(ValueError):Request('run',digest,*args)
        with self.assertRaises(ValueError):Decision(digest,None,True,())
        with self.assertRaises(ValueError):BuildTicket(digest,digest,digest,writer_version='other')
        t=Tensor('x',(1,),0,20,4,1)
        with self.assertRaises(ValueError):Inventory(a,'llama',1,20,(t,t),digest,None)
        self.assertEqual(a.components,(('model',100,digest),))
    def test_header_only_no_hash_no_execution(self):
        with patch.object(mi.gg,'_hash_file',side_effect=AssertionError('hash called')):
            v=sp.inspect(self.p,self.src,fast=True)
        self.assertIsNone(v['sha256']);self.assertEqual(v['decoder_status'],'NOT_VALIDATED');self.assertFalse(v['structural_candidate'])
        self.assertEqual(v['hash_status'],'HEADER_ONLY')
    def test_malformed_matrix_before_hash_and_writer(self):
        cases=[
            b'not gguf',fixture(version=2),fixture()[:-1],b'GGUF'+i(3)+u(2**64-1)+u(0),
            b'GGUF'+i(3)+u(1)+u(1)+u(2**64-1),
            fixture(m=DEFAULT_META+[DEFAULT_META[0]]),
            fixture(m=DEFAULT_META+[meta('bad',9,i(8)+u(2**64-1))]),
            fixture(t=[tensor('dup',[4],0,0),tensor('dup',[4],0,32)]),
            fixture(t=[tensor('a',[4],0,0),tensor('b',[4],0,0)]),
            fixture(t=[tensor('a',[1],999,0)]),
            fixture(t=[tensor('a',[1],0,2**64-32)]),
            fixture(t=[tensor('a',[2**63,2**63],0,0)]),
        ]
        for n,b in enumerate(cases):
            self.src.write_bytes(b)
            with self.subTest(case=n),patch.object(mi.gg,'_hash_file',side_effect=AssertionError('hash')),patch.object(bc,'build',side_effect=AssertionError('writer')),self.assertRaises(ValueError):
                sp.prepare(self.p,self.src,self.dst)
        self.assertFalse(bc.stage_path(self.dst).exists())
        if hasattr(os,'symlink'):
            link=self.root/'link.gguf';link.symlink_to(self.src)
            with self.assertRaises(ValueError):sp.inspect(self.p,link)
    def test_schema_refusals_and_tied_rule(self):
        self.src.write_bytes(fixture())
        with patch.object(bc,'build',side_effect=AssertionError('writer')),patch.object(ld.Decoder,'allocate_kv',side_effect=AssertionError('KV')):
            a=sp.inspect(self.p,self.src);self.assertTrue(any('Q4_K' in x for x in a['reasons']))
            with self.assertRaisesRegex(ValueError,'UNSUPPORTED_FEATURE'):sp.prepare(self.p,self.src,self.dst)
            self.src.write_bytes(fixture(m=[meta('general.architecture',8,s('other')),meta('split.count',4,i(2))]))
            v=sp.inspect(self.p,self.src);self.assertTrue(any('architecture' in x for x in v['reasons']));self.assertTrue(any('shards' in x for x in v['reasons']))
            with self.assertRaises(ValueError):sp.prepare(self.p,self.src,self.dst)
            fixture_model(self.src,True,'tied');_,_,d,plan,_=mi.external(self.src)
            self.assertTrue(d.eligible);self.assertEqual(plan.output_role,'token_embd.weight')
        self.assertFalse(self.dst.exists())
    def test_contract_keys_and_recovery(self):
        a=sp.inspect(self.p,self.src);p=self.prepare();v=sp.validate(self.p,self.dst,p['sha256']);l=sp.load(self.p,self.dst,p['sha256'])
        for r,keys in ((a,'status sha256 source_bytes architecture tensor_count quantization tokenizer license_declared structural_candidate decoder_status resource_preflight estimated_max_new_disk_bytes'),(p,'status sha256 inspection conversion validation'),(p['conversion'],'status sha256 bytes reused_bytes manifest_sha256 tensor_count scope product_resources'),(v,'status sha256 source_sha256 architecture context vocabulary truth neural semantic'),(l,'status sha256 source_sha256 architecture context vocabulary truth neural semantic')):
            self.assertTrue(set(keys.split())<=set(r))
        self.assertEqual(a['plan_id'],v['plan_id']);self.assertEqual(a['inventory_id'],v['inventory_id']);self.assertEqual(p['sha256'],sp.FIXTURE_SHA)
        copy_path=self.root/'same.gguf';shutil.copyfile(self.src,copy_path);self.assertEqual(sp.inspect(self.p,copy_path)['inventory_id'],a['inventory_id'])
        with patch.object(bc,'build',side_effect=AssertionError('recopy')):
            z=sp.recover(self.p,self.src,self.dst,a['sha256'])
            self.assertTrue({'status','sha256','validation'}<=set(z));self.assertEqual(z['sha256'],p['sha256'])
        self.assertEqual(json.loads(mi.external(self.src)[1].policy_json)['license_verified'],False)
    def test_exact_run_and_runtime_guard_mock(self):
        brain=self.prepare()
        def fake(path,expected,prompt,limit,**kw):
            with bc.BrainReader(path,expected) as r:
                _,inv,_,_,probe=mi.from_brain(r);count=len(probe.tokenizer.encode(prompt))
                kw['admission'](probe,count,min(probe.context,count+limit-1))
            return dict(status='EXPERIMENTAL_GENERATION',stop_reason='TOKEN_LIMIT',selected_ids=[9],generated_ids=[9],prompt_ids=[1,8],text='private-answer')
        self.generator.side_effect=fake
        r=sp.run(self.p,self.dst,brain['sha256'],'ab',3)
        self.assertTrue({'status','route','truth','result','product_resources'}<=set(r))
        self.assertEqual(r['resource_plan']['prompt_tokens'],2);self.assertEqual(r['resource_plan']['horizon'],4)
        self.assertEqual(r['receipt']['selected_count'],1);self.assertTrue(r['receipt']['runtime_digest'])
        # Change only time/ID; same technical identity. Raw prompt hash stays local.
        r2=sp.run(self.p,self.dst,brain['sha256'],'ab',3)
        self.assertEqual(r['receipt']['technical_id'],r2['receipt']['technical_id']);self.assertNotEqual(r['receipt']['operation_id'],r2['receipt']['operation_id'])
        self.assertNotIn('private-answer',json.dumps(op.redact(r)));self.assertNotIn('local_prompt_digest',json.dumps(op.redact(r)))
    def test_c19_route_and_cache_uses_admission_mock(self):
        brain=self.prepare()
        def fake(path,expected,prompt,limit,**kw):
            with bc.BrainReader(path,expected) as r:
                _,inv,_,_,probe=mi.from_brain(r);count=len(probe.tokenizer.encode(prompt))
                kw['admission'](probe,count,min(probe.context,count+limit-1))
            return dict(status='EXPERIMENTAL_GENERATION',scope='NOT_REAL_MODEL_QUALIFIED',strategy='GREEDY_LOWEST_ID_TIE',prompt_ids=[1,8],selected_ids=[9],generated_ids=[9],text='synthetic',stop_reason='TOKEN_LIMIT',context_length=16,kv_positions=2)
        self.generator.side_effect=fake
        for expected in ('NEURAL_C17','NEURAL_C17','EXACT_NEURAL_REUSE'):
            r=sp.run(self.p,self.dst,brain['sha256'],'ab',3,route='C19')
            self.assertEqual(r['route'],expected);self.assertIsNone(r['truth'])
        self.assertEqual(self.generator.call_count,2)
        before=self.generator.call_count
        with patch.object(sp,'available_ram',return_value=0),self.assertRaises(ValueError):sp.run(self.p,self.dst,brain['sha256'],'ab',3,route='C19')
        self.assertEqual(self.generator.call_count,before)
    def test_context_full_no_new_selection_mock(self):
        brain=self.prepare();prompt='a'*15
        def fake(path,expected,text,limit,**kw):
            with bc.BrainReader(path,expected) as r:
                _,_,_,_,probe=mi.from_brain(r);tokens=len(probe.tokenizer.encode(text))
                self.assertEqual(tokens,probe.context);kw['admission'](probe,tokens,tokens)
            return dict(status='EXPERIMENTAL_GENERATION',stop_reason='CONTEXT_LIMIT',selected_ids=[],generated_ids=[],text='')
        self.generator.side_effect=fake
        r=sp.run(self.p,self.dst,brain['sha256'],prompt,5)
        self.assertTrue(r['resource_plan']['context_full']);self.assertEqual(r['receipt']['selected_count'],0)
    def test_changed_profile_between_phases_refused(self):
        a=sp.inspect(self.p,self.src)
        real=sp._target
        def change(*args):
            v=real(*args);self.p.configure(budget_mib=2);return v
        with patch.object(sp,'_target',side_effect=change),patch.object(bc,'build',side_effect=AssertionError('writer')),self.assertRaises(ValueError):
            sp.convert(self.p,self.src,self.dst,a['sha256'])
        self.assertFalse(self.dst.exists());self.assertFalse(bc.stage_path(self.dst).exists())
    def test_exact_prompt_over_context_and_cancel_no_generator(self):
        brain=self.prepare()
        r=sp.run(self.p,self.dst,brain['sha256'],'ab',3,cancel=lambda:True)
        self.assertEqual(r['status'],'CANCELLED');self.assertEqual(r['receipt']['selected_count'],0)
        with self.assertRaises(ValueError):sp.run(self.p,self.dst,brain['sha256'],'a b '*20+'a',3)
        self.generator.assert_not_called()
    def test_context_full_and_budget_boundaries(self):
        _,inv,_,_,probe=mi.external(self.src)
        kw=dict(prompt_tokens=probe.context,output_limit=5,array_budget=4*1024**2,available_ram=8*1024**3,reserve_ram=0,available_disk=None,reserve_disk=0,additional_disk=0,header_bytes=inv.header_bytes,operation='run')
        r=rp.estimate(probe,**kw);self.assertTrue(r.context_full);self.assertEqual(r.horizon,probe.context);self.assertTrue(r.eligible)
        # Exact minimum one-tile floor from existing governor.
        g=ad.Governor(4*1024**2,None,'cpu');g.plan(probe,probe.context)
        floor=g.kv_bytes+g.activation_reserve+g.tile_reserve+4*ld.TILE*max(probe.d,probe.ff)
        # Governor global 128 KiB floor also remains in force.
        floor=max(floor,ad.MIN_BUDGET)
        self.assertTrue(rp.estimate(probe,**dict(kw,array_budget=floor)).eligible)
        with self.assertRaises(ValueError):rp.estimate(probe,**dict(kw,array_budget=floor-1))
    def test_pressure_at_allocation_no_kv(self):
        brain=self.prepare()
        def allocation(path,expected,prompt,limit,**kw):
            # Real allocate_kv path until the admission guard; NumPy allocation forbidden.
            with patch.object(sp,'available_ram',return_value=0),patch.object(ad.np,'zeros',side_effect=AssertionError('KV allocated')):
                with ad.AdaptiveDecoder(path,expected,prompt=prompt,limit=limit,admission=kw['admission']):raise AssertionError('entered')
        self.generator.side_effect=allocation
        with self.assertRaises(ValueError) as e:sp.run(self.p,self.dst,brain['sha256'],'ab',3)
        self.assertEqual(e.exception.receipt['status'],'REFUSED')
    def test_pressure_copy_pause_and_ticket_resume(self):
        a=sp.inspect(self.p,self.src);n=[0]
        def progress(done,total):
            if done:n[0]=1
            return False
        with patch.object(bc,'CHUNK',1024),patch.object(sp,'available_ram',side_effect=lambda:0 if n[0] else 8*1024**3):
            with self.assertRaises(bc.Paused) as e:sp.convert(self.p,self.src,self.dst,a['sha256'],progress=progress)
        self.assertEqual(e.exception.receipt['status'],'PAUSED');self.assertFalse(self.dst.exists())
        j=bc.state_read(bc.stage_path(self.dst)/'journal.json')
        self.assertGreater(j['committed'],0);self.assertEqual(j['prefix_sha256'],hashlib.sha256(self.src.read_bytes()[:j['committed']]).hexdigest())
        # Copying a ticketed checkpoint to a new destination must not adopt.
        other=self.root/'other.bcebrain';shutil.copytree(bc.stage_path(self.dst),bc.stage_path(other))
        with patch.object(bc,'build',side_effect=AssertionError('writer')),self.assertRaisesRegex(ValueError,'RESUME_MISMATCH'):sp.convert(self.p,self.src,other,a['sha256'])
        with patch.object(bc,'CHUNK',1024):r=sp.convert(self.p,self.src,self.dst,a['sha256'])
        self.assertEqual(r['sha256'],sp.FIXTURE_SHA);self.assertGreater(r['reused_bytes'],0)
    def test_legacy_journal_and_corruption(self):
        a=sp.inspect(self.p,self.src)
        with patch.object(bc,'CHUNK',1024):
            with self.assertRaises(bc.Paused):bc.build(self.src,self.dst,expected_source=a['sha256'],cancel=lambda n:n>=1024)
        work=bc.stage_path(self.dst);initial=(work/'journal.json').read_bytes();data=work/'data'
        with data.open('r+b') as f:f.seek(9);b=f.read(1);f.seek(9);f.write(bytes([b[0]^1]))
        corrupted=data.read_bytes()
        with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,a['sha256'])
        self.assertEqual((work/'journal.json').read_bytes(),initial);self.assertEqual(data.read_bytes(),corrupted)
        with data.open('r+b') as f:f.seek(9);f.write(b)
        r=sp.convert(self.p,self.src,self.dst,a['sha256']);self.assertEqual(r['sha256'],sp.FIXTURE_SHA)
    def test_alias_existing_and_ticket_tamper_no_write(self):
        a=sp.inspect(self.p,self.src)
        with patch.object(bc,'build',side_effect=AssertionError('writer')):
            with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.src,a['sha256'])
            self.dst.write_bytes(b'protected')
            with self.assertRaises(ValueError):sp.convert(self.p,self.src,self.dst,a['sha256'])
        self.assertEqual(self.dst.read_bytes(),b'protected')
    def test_source_swap_at_writer_handle_refused(self):
        a=sp.inspect(self.p,self.src);real=bc.build
        def swapped(source,target,**kw):
            fixture_model(self.src,False);return real(source,target,**kw)
        with patch.object(bc,'build',side_effect=swapped),self.assertRaises(ValueError) as e:
            sp.convert(self.p,self.src,self.dst,a['sha256'])
        self.assertEqual(e.exception.receipt['source_sha256'],a['sha256'])
        self.assertFalse(self.dst.exists());self.assertFalse(bc.stage_path(self.dst).exists())
        with patch.object(bc,'build',side_effect=AssertionError('writer')),self.assertRaises(ValueError):
            sp.convert(self.p,self.src,self.dst,a['sha256'])
    def test_ticket_prefix_digest_tamper(self):
        a=sp.inspect(self.p,self.src)
        with patch.object(bc,'CHUNK',1024),self.assertRaises(bc.Paused):
            sp.convert(self.p,self.src,self.dst,a['sha256'],progress=lambda n,total:n>=1024)
        work=bc.stage_path(self.dst);j=bc.state_read(work/'journal.json');j['prefix_sha256']='0'*64;bc.state_write(work,j)
        raw=(work/'journal.json').read_bytes();data=(work/'data').read_bytes()
        with self.assertRaisesRegex(ValueError,'prefix checksum'):sp.convert(self.p,self.src,self.dst,a['sha256'])
        self.assertEqual((work/'journal.json').read_bytes(),raw);self.assertEqual((work/'data').read_bytes(),data);self.assertFalse(self.dst.exists())
    def test_failure_receipt_and_redaction(self):
        a=sp.inspect(self.p,self.src);fixture_model(self.src,False)
        with self.assertRaises(ValueError) as e:sp.prepare(self.p,self.src,self.dst,expected=a['sha256'],parent_operation_id=a['receipt']['operation_id'])
        q=e.exception.receipt;self.assertEqual(q['reason_code'],'SOURCE_CHANGED');self.assertEqual(q['parent_operation_id'],a['receipt']['operation_id']);self.assertEqual(q['source_sha256'],a['sha256'])
        v={'status':'REFUSED','receipt':q,'detail':'private marker','result':{'selected_ids':[1],'text':'private marker','path':str(self.root)}}
        target=self.root/'report.json';out=sp.save_report(self.p,target,v);raw=target.read_bytes()
        self.assertEqual(out['sha256'],hashlib.sha256(raw).hexdigest());self.assertNotIn(b'private marker',raw);self.assertNotIn(str(self.root).encode(),raw)
        self.assertNotIn(b'profile_local',raw);self.assertIn(b'SOURCE_CHANGED',raw)
    def test_c17_paired_aggregate_and_negative_controls(self):
        path=HERE.parent/'c17'/'qualification.json'
        if not path.exists():path=path.with_name('qualification-input.json')
        archive=path.read_bytes();data=json.loads(archive)
        self.assertEqual(aggregate(data),dict(selected_pairs=99,emissions_per_variant=93,special_stops=6,logits_compared=990,request_pairs=18,max_abs_logit_delta=0.,tier_policy_pairs=6))
        def rows(x):return x['tiers'][0]['runs'][1]['results']
        def remove(x):rows(x).pop()
        def duplicate(x):rows(x)[-1]=copy.deepcopy(rows(x)[0])
        def swap(x):r=rows(x);r[0],r[1]=r[1],r[0]
        def baseline(x):r=x['tiers'][0]['runs'][0]['results'];r[-1]=copy.deepcopy(r[0])
        def policy(x):x['tiers'][0]['runs'].pop()
        def nan(x):rows(x)[0]['logits'][0][0]=float('nan')
        def shape(x):rows(x)[0]['logits'][0].pop()
        def double(x):x['tiers'][0]['runs'][1]['comparison']['exact_selected_ids']*=2
        for mutation in (remove,duplicate,swap,baseline,policy,nan,shape,double):
            with self.subTest(mutation=mutation.__name__):
                altered=copy.deepcopy(data);mutation(altered)
                with self.assertRaises(ValueError):aggregate(altered)
        self.assertEqual(path.read_bytes(),archive)
if __name__=='__main__':unittest.main()

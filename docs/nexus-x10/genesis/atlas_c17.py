"""G16.2: opt-in Atlas Dynamic provider over the existing C17 CPU decoder.

Only trusted in-process callers; no imported receipt, new parser, model acquisition,
or external ANN/GPU fallback. Actual host fit is advisory, never an OS process cap.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib
import math
import re
import time
import sys

import atlas_dynamic as dynamic
import atlas_adapter as atlas
import neural_memory as memory
import universal_placement as placement

SCHEMA=dynamic.SCHEMA
PROVIDER='C17_ADAPTIVE_CPU_FILE_SLICES'
RUNTIME=hashlib.sha256(memory.canonical(dict(pins=memory.PINS,numpy=memory.ad.np.__version__))).hexdigest()
SOURCE_PINS={
    'docs/nexus-x10/genesis/neural_memory.py':'d2f4c9460daacd2fe55a078e9d932adbab994adbd51e394db3eab77e0a270e5f',
    'docs/nexus-x10/genesis/atlas_adapter.py':'adf37016746b88202ba62df40b5456a9a674c9c0a91cb390ee020edb7056b967',
    'docs/ann/model_map.py':'1c07921b1a835c0e2db8db545a8eab1dc7a3895e8549893956487b69260c06da',
    'docs/ann/hardware_discovery.py':'0f3fb08e65ceaad9d01d8da45f05ef6541f2018923a889bd838272251fd1b501',
    'docs/ann/hardware_governor.py':'5d3848d5dfedbb87d06dd40b3b7ffab41adc44bdf58fba5586751a80d4ae65c5',
    'docs/ann/real_model_probe.py':'9fdf5c8356b5188765c6ef13a1694539cb55d4d367059dfe745e15accff17ee4',
    'docs/ann/backend_bridge.py':'a0e25aea85af6edddb7c776a8fb45e1782e7ebe7f9b7d85af3b7e8708c4511cf',
    'research/bce-executable-memory/BCE-RACA/cog004_resources.py':'882ef164fc920dfbca0d9a135af81a0f4b716aa6f124da0166f3316af5e22f68',
    'research/bce-executable-memory/BCE-RACA/cognitive_frames.py':'9fe7f8ce70637d7389ae64fe613c8e7d8096770a3bbbbabb4d051543d24ae2ef',
}
FIXTURES={
    '233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911':(
        '4eb9bb6c24bfc58e2ccd7e857ba8d464149041f837f6893ea954e10b7468e3b6',
        'e7e48ebf732df9ac721b8f3c3daf85f8c3d38d787c32fc37151f952fe8742156'),
    'ae4de335038fa5174785d13c543ade705c7aa72f4ba9adca3859a0f77ce9d099':(
        '1ea29f4c4dd24ab8e72b7b501cf01c3e9af8d6c07e659528e57488190f729fe7',
        '96151937c5806ee05cac9df0ff664fe6842d1468b2bd5d6b8e744f5eb28ad66d'),
}
FIXTURE_SIZES=dict(zip(FIXTURES,(66547,2822494)))
need=memory.need


@dataclass(frozen=True)
class Binding:
    artifact_sha256:str
    model_sha256:str
    map_sha256:str
    runtime_sha256:str
    role:str='Rapid'
    def valid(self):
        return (all(atlas.is_digest(x) for x in (self.artifact_sha256,self.model_sha256,self.map_sha256,self.runtime_sha256))
                and self.runtime_sha256==RUNTIME and memory.ad.np.__version__=='2.3.5' and self.role=='Rapid')
    def fixture(self):
        return FIXTURES.get(self.artifact_sha256)==(self.model_sha256,self.map_sha256)


def verify_sources():
    memory.verify_sources()
    for path,pin in SOURCE_PINS.items():
        p=memory.ROOT/path
        need(memory.sha(p)==pin,'HOLD_PROVIDER_SOURCE')
        mod=sys.modules.get(p.stem)
        if mod is not None:
            need(Path(mod.__file__).resolve()==p.resolve(),'HOLD_PROVIDER_SOURCE_PATH')


def _provider_id():
    return hashlib.sha256(memory.canonical({str(p.relative_to(memory.ROOT)):memory.sha(p)
        for p in (Path(__file__).resolve(),Path(dynamic.__file__).resolve(),Path(placement.__file__).resolve())})).hexdigest()


def _failure(exc):
    text=str(exc)
    return text if re.fullmatch(r'HOLD_[A-Z0-9_]{1,100}',text) else type(exc).__name__


def _empty(status,*,attempted=False,release='NOT_STARTED',dispatches=0):
    return dict(schema=SCHEMA,provider=PROVIDER,status=status,session_scope='C17_REQUEST_LOCAL',
                evidence_class='NO_ADMITTED_OBSERVATION',real_trace='NOT_RUN',backend_invoked=attempted,
                real_dispatches=dispatches,release=release,observations={},estimates={},
                capabilities=dict(dynamic.OPAQUE),physical_qualification='NOT_RUN',
                trained_model_qualification='NOT_RUN',authority=False,product_decision='NO_CHANGE')


def _held_map(reader,binding,project_declared_model):
    """Same C14 verified payload descriptor, same G11 parser and map oracle."""
    reader.check()
    need(reader.sha256==binding.artifact_sha256 and reader.manifest['source_sha256']==binding.model_sha256
         and reader.manifest['payload_offset']==8,'HOLD_C17_CONTAINER_BINDING')
    size=reader.manifest['source_bytes']
    stream=reader.segment()
    report=atlas.mm._parse_ann_header(stream,size)
    declared=atlas._declared_model_type(stream,size,report) if project_declared_model else None
    # C14 already hashed the entire original payload and checked it on this descriptor.
    report.update(sha256=reader.manifest['source_sha256'],hash_status='FULL_SHA256')
    mapping=atlas.mm._from_inspection(report)
    nodes=atlas._validate_projection(report,mapping,binding.model_sha256,binding.map_sha256,declared_type=declared)
    need(set(reader.index)==set(mapping['tensors']),'HOLD_C17_TENSOR_SET')
    for name,t in mapping['tensors'].items():
        r=reader.index[name]
        need((t['shape'],t['type_id'],t['file_offset'],t['bytes'])==
             (r['dimensions'],r['type_id'],r['file_offset'],r['bytes']),'HOLD_C17_TENSOR_MAP')
    reader.check()
    return mapping,nodes


def _host_key(h):
    return (h.cpu_sha256,h.volume_sha256,h.work_volume_sha256,h.ram_total,h.cores)


def _fit(host,requested,fixture):
    p=placement.propose_c17(host,requested_array_bytes=requested,fixture=fixture)
    need(p['status']=='PLAN_ONLY' and p['authority'] is False,'HOLD_C17_HOST_RESERVE')
    return p['selected']


def _span(mapping,name,start,rows):
    """Reuse the original ANN block oracle; convert payload to container coordinates."""
    t=mapping['tensors'][name]
    need(type(start) is int and type(rows) is int and 0<=start<math.prod(t['shape'][1:])
         and 0<rows<=math.prod(t['shape'][1:])-start and rows<=memory.ld.TILE*memory.ad.MAX_AHEAD,
         'HOLD_C17_EVENT_ROWS')
    blocks=t['shape'][0]//t['block_elements']
    return atlas.mm.block_range(mapping,name,start*blocks,rows*blocks)


class _FixtureReader(memory.bc.BrainReader):
    # Check the held descriptor's size before the original full verification scan.
    def _bind(self,path,f,*,expected,authenticated,ledger):
        need(memory.bc.gg._file_identity(f)[2]==FIXTURE_SIZES.get(expected),'HOLD_C17_FIXTURE_SIZE')
        return super()._bind(path,f,expected=expected,authenticated=authenticated,ledger=ledger)


class _Decoder(memory.MemoryDecoder):
    def __init__(self,path,binding,initial,initial_plan,get_host,*,fixture,project_declared_model,prompt,limit,cache_bytes,read_ahead_cap,provider_sha256):
        super().__init__(path,binding.artifact_sha256,prompt=prompt,limit=limit,
                         budget=initial_plan['array_budget_bytes'],cache_bytes=cache_bytes,read_ahead_cap=read_ahead_cap)
        self.reader=_FixtureReader(path,binding.artifact_sha256)
        self.provider_sha256=provider_sha256
        self.expected_binding=binding;self.initial=initial;self.get_host=get_host
        self.fixture=fixture;self.project_declared_model=project_declared_model
        self.mapping=None;self.map_summary=None;self.plan=None;self.attempted_forward=False
        self.mapped_events=0;self.mapped_calls=0;self.mapped_bytes=0;self.mapped_decodes=0
        self.mapped_decoded_bytes=0;self.mapped_hits=0;self.mapped_mat=0;self.mapped_forward=0
        # Original AdaptiveDecoder.allocate_kv invokes this after exact schema and
        # Governor.plan but BEFORE any request KV allocation or tensor computation.
        self.admission=self._admit

    def _admit(self,d,prompt_count,capacity):
        need(d is self and self.plan is None and self.k is None and self.v is None,'HOLD_C17_ADMISSION_BOUNDARY')
        need(type(prompt_count) is int and 0<prompt_count and prompt_count+self.limit<=self.context
             and self.limit<=self.context//2 and capacity==prompt_count+self.limit-1,'HOLD_C17_CONTEXT')
        mapping,nodes=_held_map(self.reader,self.expected_binding,self.project_declared_model)
        # Reobserve after original integrity/schema and Atlas map work; no stale sample.
        fresh=self.get_host()
        need(_host_key(fresh)==_host_key(self.initial),'HOLD_C17_HOST_REVISION')
        plan=_fit(fresh,self.g.budget,self.fixture)
        need(plan['array_budget_bytes']==self.g.budget and self.g.envelope<=self.g.budget,'HOLD_C17_BUDGET_CHANGED')
        kv_bytes=self.layers*capacity*self.kv*self.hd*8
        need(kv_bytes==self.g.kv_bytes and self.g.slab_limit>0,'HOLD_C17_GEOMETRY')
        self.reader.check()
        need(fresh.valid(time.monotonic_ns(),self.fixture),'HOLD_C17_HOST_STALE')
        self.mapping=mapping
        self.map_summary=dict(map_sha256=mapping['map_sha256'],architecture=mapping['architecture'],
                              tensor_count=len(mapping['tensors']),macro_count=len(nodes),
                              source_bytes=mapping['file_bytes'],map_scope='G11_SAME_C14_HELD_PAYLOAD')
        self.plan=dict(plan,context_tokens=self.context,prompt_tokens=prompt_count,max_new_tokens=self.limit,
                       kv_capacity=capacity,estimated_kv_bytes=kv_bytes,estimated_array_envelope_bytes=self.g.envelope,
                       admitted_slab_bytes=self.g.slab_limit,admitted_cache_bytes=self.g.cache_limit,
                       admission_scope='BEFORE_ORIGINAL_KV_ALLOCATION')

    def allocate_kv(self):
        super().allocate_kv()
        b=self.expected_binding
        need(self.plan is not None and self.binding['source_sha256']==b.model_sha256
             and self.binding['artifact_sha256']==b.artifact_sha256 and self.binding['runtime_sha256']==b.runtime_sha256,
             'HOLD_C17_ACTIVE_BINDING')
        self.allocated_kv_bytes=int(self.k.nbytes+self.v.nbytes)
        need(self.allocated_kv_bytes==self.plan['estimated_kv_bytes'],'HOLD_C17_KV_ALLOCATION')
        self.chain.update(memory.canonical(dict(binding=asdict(b),provider_sha256=self.provider_sha256,host=self.plan,map=self.map_summary)))

    def step(self,token,*,stage_sink=None):
        self.attempted_forward=True
        return super().step(token,stage_sink=stage_sink)

    def event(self,kind,**fields):
        # Validate each actual G16.1 event, not only the retained twelve samples.
        need(self.mapping is not None and self.plan is not None,'HOLD_C17_EVENT_BEFORE_ADMISSION')
        if kind in ('FILE_READ','DECODED_TILE','DECODED_CACHE_HIT','CACHE_LOOKUP_MISS'):
            name,start,rows=(fields[k] for k in ('tensor','start','rows'))
            span=_span(self.mapping,name,start,rows)
            cols=self.mapping['tensors'][name]['shape'][0]
            if kind=='FILE_READ':
                need(fields['artifact_offset']==8+span['offset'] and fields['bytes']==span['bytes'],'HOLD_C17_READ_MAP')
                self.mapped_calls+=1;self.mapped_bytes+=span['bytes']
            elif kind=='DECODED_TILE':
                need(fields['artifact_offset']==8+span['offset'] and fields['raw_bytes']==span['bytes']
                     and fields['decoded_bytes']==rows*cols*4,'HOLD_C17_DECODE_MAP')
                self.mapped_decodes+=1;self.mapped_decoded_bytes+=span['bytes']
            elif kind=='DECODED_CACHE_HIT':
                need(fields['bytes']==rows*cols*4,'HOLD_C17_CACHE_MAP');self.mapped_hits+=1
        elif kind=='MATRIX_COMPLETED':
            t=self.mapping['tensors'][fields['tensor']]
            need(len(t['shape'])==2 and fields['rows']==t['shape'][1],'HOLD_C17_MATRIX_MAP');self.mapped_mat+=1
        elif kind=='FORWARD_COMPLETED':
            need(fields['logits']==self.tokenizer.size,'HOLD_C17_FORWARD_MAP');self.mapped_forward+=1
        else:raise ValueError('HOLD_C17_EVENT_KIND')
        self.mapped_events+=1
        super().event(kind,**fields)

    def observation(self,resources):
        r=super().observation(resources)
        need((self.mapped_events,self.mapped_calls,self.mapped_bytes,self.mapped_decodes,self.mapped_decoded_bytes,
              self.mapped_hits,self.mapped_mat,self.mapped_forward)==
             (r['event_count'],r['read_calls'],r['raw_bytes'],r['decoded_misses'],r['decoded_raw_bytes'],
              r['cache_hits'],r['mat_calls'],r['forward_steps']),'HOLD_C17_ATLAS_RECONCILIATION')
        return r


def _released(d):
    return d._closed and d.reader.closed and d.k is None and d.v is None and not d.cache and d.pending is None


def _execute(binding,brain,work_dir,*,get_host,fixture,requested_array_bytes,cache_bytes,read_ahead_cap,
             project_declared_model,prompt,limit,cancel):
    started=time.perf_counter_ns()
    created=[]
    try:
        verify_sources();provider_sha256=_provider_id()
        initial=get_host();plan=_fit(initial,requested_array_bytes,fixture)
    except Exception as exc:
        return dict(_empty('HOLD_C17_HOST_OR_SOURCE_PREFLIGHT'),failure_code=_failure(exc))
    def factory(p,sha):
        need(sha==binding.artifact_sha256,'HOLD_C17_CONTAINER_BINDING')
        d=_Decoder(p,binding,initial,plan,get_host,fixture=fixture,project_declared_model=project_declared_model,
                   prompt=prompt,limit=limit,cache_bytes=cache_bytes,read_ahead_cap=read_ahead_cap,provider_sha256=provider_sha256)
        created.append(d);return d
    try:
        generation=memory.ng.generate(brain,binding.artifact_sha256,prompt,limit,cancel=cancel,_decoder_factory=factory)
        need(len(created)==1,'HOLD_C17_SESSION_COUNT')
        d=created[0];r=d.observation(generation['resources']);verify_sources()
        need(d.plan is not None and r['released'] is True and _provider_id()==provider_sha256,'HOLD_C17_RELEASE_OR_PROVIDER_REVISION')
        if not (r['forward_steps']>0 and r['raw_bytes']>0 and r['mat_calls']>0):
            return _empty('HOLD_C17_NO_CONSUMER',attempted=True,release='READER_KV_CACHE_RELEASED',dispatches=0)
        if generation['status']!='EXPERIMENTAL_GENERATION' or not generation['generated_ids']:
            return _empty('HOLD_C17_COMPLETION',attempted=True,release='READER_KV_CACHE_RELEASED',dispatches=0 if fixture else 1)
        o=dict(r);o.pop('samples') # not needed; no tensor or prompt payload in Atlas receipt
        result=_empty('PASS_C17_FIXTURE_CONTRACT' if fixture else 'PASS_SCOPED_C17_FIXTURE',
                      attempted=True,release='READER_KV_CACHE_RELEASED',dispatches=0 if fixture else 1)
        result.update(session=r['session'],binding=dict(**asdict(binding),provider_sha256=provider_sha256,manifest_sha256=r['manifest_sha256'],
                         cpu_sha256=d.plan['cpu_sha256'],volume_sha256=d.plan['volume_sha256'],
                         work_volume_sha256=d.plan['work_volume_sha256'],session=r['session']),
                      evidence_class='AUTHORED_FIXTURE_CONTRACT_ONLY' if fixture else 'DIRECT_C17_AUTHORED_FIXTURE_OS_FIT',
                      real_trace='NOT_RUN' if fixture else 'OBSERVED_SCOPED_AUTHORED_FIXTURE',
                      observations=dict(logical_memory=o,map=d.map_summary,mapped_event_count=d.mapped_events,
                          selected_tokens=len(generation['selected_ids']),generated_tokens=len(generation['generated_ids']),
                          stop_reason=generation['stop_reason'],output_sha256=hashlib.sha256(memory.canonical(
                              {k:generation[k] for k in ('prompt_ids','selected_ids','generated_ids','text','stop_reason')})).hexdigest(),
                          end_to_end_ns=time.perf_counter_ns()-started,
                          allocated_kv_array_bytes=d.allocated_kv_bytes,os_host_budget_at_admission=d.plan['host_budget_observed'] if not fixture else None),
                      estimates=dict(placement=d.plan),capabilities=dict(dynamic.OPAQUE,operators='MATRIX_AND_FORWARD_LOGICAL',
                          transfers='OBSERVED_VERIFIED_FILE_RANGE_TO_CPU_TILE',quantized_blocks='OBSERVED_LOGICAL_SPANS',
                          kv_cache_actual='ALLOCATED_ARRAY_BYTES_ONLY',native_session_id='C17_REQUEST_LOCAL',
                          physical_ssd_io='UNOBSERVED',async_transfer='UNSUPPORTED',gpu_transfer='UNSUPPORTED'))
        return result
    except Exception as exc:
        d=created[0] if len(created)==1 else None
        release='READER_KV_CACHE_RELEASED' if d is not None and _released(d) else 'UNVERIFIED' if d is not None else 'NOT_STARTED'
        return dict(_empty('HOLD_C17_EXECUTION_OR_IDENTITY',attempted=d is not None,release=release,
                      dispatches=None if d is not None and d.attempted_forward and not fixture else 0),failure_code=_failure(exc))


def run(binding,brain,work_dir,*,authorize=False,requested_array_bytes=memory.ad.DEFAULT_BUDGET,
        cache_bytes=None,read_ahead_cap=4,project_declared_model=False,prompt='ab',limit=3,cancel=None):
    """Only direct local OS sampling, exact pinned authored fixtures, no public fixture override."""
    if authorize is not True:return _empty('NOT_RUN_NOT_AUTHORIZED')
    if type(binding) is not Binding or not binding.valid():return _empty('HOLD_C17_BINDING')
    if not binding.fixture():return _empty('HOLD_C17_TRAINED_MODEL_UNQUALIFIED')
    if (type(requested_array_bytes) is not int or not memory.ad.MIN_BUDGET<=requested_array_bytes<=memory.ad.MAX_BUDGET
        or type(read_ahead_cap) is not int or not 1<=read_ahead_cap<=memory.ad.MAX_AHEAD
        or cache_bytes is not None and (type(cache_bytes) is not int or not 0<=cache_bytes<=memory.ad.MAX_CACHE)
        or type(project_declared_model) is not bool or type(prompt) is not str or len(prompt)>256
        or type(limit) is not int or not 1<=limit<=4 or cancel is not None and not callable(cancel)):
        return _empty('HOLD_C17_OPTIONS')
    try:
        brain=Path(brain).absolute();work_dir=Path(work_dir).absolute()
        if brain.suffix.lower()!='.bcebrain' or not brain.is_file() or not work_dir.is_dir():
            return _empty('NOT_RUN_EXISTING_C17_INPUT_REQUIRED')
        # Bound pre-verification input to the exact known fixture sizes, never walk arbitrary models.
        expected_size=FIXTURE_SIZES[binding.artifact_sha256]
        if brain.stat().st_size!=expected_size:return _empty('HOLD_C17_FIXTURE_SIZE')
    except (OSError,ValueError,TypeError):return _empty('NOT_RUN_EXISTING_C17_INPUT_REQUIRED')
    return _execute(binding,brain,work_dir,get_host=lambda:placement.capture_host(brain.parent,work_dir),fixture=False,
                    requested_array_bytes=requested_array_bytes,cache_bytes=cache_bytes,read_ahead_cap=read_ahead_cap,
                    project_declared_model=project_declared_model,prompt=prompt,limit=limit,cancel=cancel)

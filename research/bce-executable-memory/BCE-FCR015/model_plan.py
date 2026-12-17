"""Schema-only C15 preflight: same configure_schema as the decoder, no KV allocation."""
from dataclasses import asdict
from types import SimpleNamespace
import llama_decoder as ld
import gguf_inspector as gg
from conversion_contracts import Decision, ModelPlan, key

def evaluate(inventory,stream,size,report):
    reasons=[]
    if inventory.architecture!='llama':reasons.append('architecture: dense llama only')
    if inventory.shard_count!=1:reasons.append('shards: single shard only')
    for t in inventory.tensors:
        if t.type_id not in ld.TYPES:reasons.append('type: '+gg.QUANT[t.type_id][0]+' '+t.name)
    if report['tokenizer']['model']!='llama':reasons.append('tokenizer: SentencePiece Llama only')
    if report['tokenizer']['chat_template_present']:reasons.append('tokenizer: chat template unsupported')
    # C15 did not qualify alternate explicit quantization versions.
    if inventory.quant_version is not None:reasons.append('quantization version: explicit version not qualified')
    plan=probe=None
    if not reasons:
        try:
            stream.seek(0)
            m=ld.read_metadata(stream,size)
            index={t['name']:t for t in report['tensors']}
            probe=object.__new__(ld.Decoder)
            probe.configure_schema(m,index)
            ld.require(probe.layers*probe.context*probe.kv*probe.hd*8<=32*1024**2,'KV budget')
            probe.reader=SimpleNamespace(index=index)
            graph={k:v for k,v in m.items() if not k.startswith('tokenizer.')}
            graph['tensors']=[(t.name,t.axes,t.type_id) for t in inventory.tensors]
            graph['output_role']=probe.output
            tokenizer={k:v for k,v in m.items() if k.startswith('tokenizer.')}
            plan=ModelPlan('llama',key(tokenizer),key(graph),probe.output,(probe.layers,probe.context,probe.d,probe.h,probe.kv,probe.hd,probe.ff))
        except (ValueError,TypeError,KeyError,OverflowError) as e:
            reasons.append(str(e));plan=probe=None
    decision=Decision(inventory.source.id,plan.id if plan else None,not reasons,tuple(reasons))
    return decision,plan,probe

"""Schema-only C15 preflight: same configure_schema as the decoder, no KV allocation."""
from dataclasses import asdict
from types import SimpleNamespace
import llama_decoder as ld
import gguf_inspector as gg
from conversion_contracts import Decision, ModelPlan, key, legacy_llama, LLAMA_V1

def evaluate(inventory,stream,size,report):
    reasons=[]
    if not legacy_llama(inventory.architecture):reasons.append('architecture: dense llama only')
    if inventory.shard_count!=1:reasons.append('shards: single shard only')
    for t in inventory.tensors:
        if t.type_id not in ld.TYPES or t.type_id not in dict(LLAMA_V1.tensor_types):reasons.append('type: '+gg.QUANT[t.type_id][0]+' '+t.name)
    if report['tokenizer']['model']!=LLAMA_V1.tokenizer_model:reasons.append('tokenizer: SentencePiece Llama only')
    if report['tokenizer']['chat_template_present']:reasons.append('tokenizer: chat template unsupported')
    # C15 did not qualify alternate explicit quantization versions.
    if inventory.quant_version is not None:reasons.append('quantization version: explicit version not qualified')
    # All header-level omissions and unknown semantics can be reported together, without weights.
    fields=set(report['metadata_fields']);policy=report.get('compatibility_policy',{})
    defaulted=set(policy.get('defaulted',{}));absent=set(policy.get('optional_absent',{}))
    if legacy_llama(inventory.architecture):
        required={'llama.'+k for k in ld.ARCH}|{'tokenizer.ggml.'+k for k in ld.TOKEN}
        reasons.extend('missing metadata: '+k for k in sorted(required-fields-defaulted))
        reasons.extend('unsupported metadata: '+k for k in sorted(fields)
                       if k not in absent and not k.startswith('general.') and not (k.startswith('llama.') and k[6:] in ld.ARCH)
                       and not (k.startswith('tokenizer.ggml.') and k[15:] in ld.TOKEN))
    plan=probe=None
    # If metadata is complete and supported, also check shapes/types even when earlier
    # independent features already disqualify the candidate. Never allocate KV.
    can_parse=legacy_llama(inventory.architecture) and not any(r.startswith(('missing metadata:','unsupported metadata:')) for r in reasons)
    if can_parse:
        try:
            stream.seek(0)
            m=ld.read_metadata(stream,size,expected_policy=policy)
            index={t['name']:t for t in report['tensors']}
            probe=object.__new__(ld.Decoder)
            probe.configure_schema(m,index)
            ld.require(probe.layers*probe.context*probe.kv*probe.hd*8<=32*1024**2,'KV budget')
            probe.reader=SimpleNamespace(index=index)
            graph={k:v for k,v in m.items() if k.startswith('llama.')}
            graph['tensors']=sorted((t.name,t.axes,t.type_id) for t in inventory.tensors)
            graph['output_role']=probe.output
            tokenizer={k:v for k,v in m.items() if k.startswith('tokenizer.')}
            if policy:
                graph['compatibility_policy']=tokenizer['compatibility_policy']=policy
            task=('greedy','ASCII_SENTENCEPIECE_LLAMA_BYTE_FALLBACK_1','TOKEN_IDS','FP32_LOGITS','LOWEST_ID_TIE') if probe.tokenizer.byte_tokens else ('greedy','ASCII_SENTENCEPIECE_LLAMA','TOKEN_IDS','FP32_LOGITS','LOWEST_ID_TIE')
            if not reasons:plan=ModelPlan('llama',key(tokenizer),key(graph),probe.output,(probe.layers,probe.context,probe.d,probe.h,probe.kv,probe.hd,probe.ff),roles=tuple(graph['tensors']),task_spec=task)
        except ld.SchemaError as e:
            reasons.extend(e.issues);plan=probe=None
        except (ValueError,TypeError,KeyError,OverflowError) as e:
            reasons.append(str(e));plan=probe=None
    if reasons:plan=probe=None
    decision=Decision(inventory.source.id,plan.id if plan else None,not reasons,tuple(reasons))
    return decision,plan,probe

"""C16 source-free bounded greedy generation, using the unchanged C15 decoder."""
import argparse
import json
import sys
import time
import numpy as np
from llama_decoder import Decoder, DecoderError, require

MAX_NEW=512
MAX_TRACE_VALUES=65536

def generate(path, expected, text, max_new_tokens=32, *, cancel=None, on_token=None, trace=False, _decoder_factory=None):
    """One verified read-only session; token-boundary cancellation, no persistent KV."""
    require(type(max_new_tokens) is int and 1<=max_new_tokens<=MAX_NEW,'max_new_tokens must be 1..512')
    require(type(trace) is bool,'trace must be boolean')
    start=time.perf_counter();cpu=time.process_time()
    stopped=cancel if cancel is not None else lambda:False
    selected=[];emitted=[];pieces=[];logit_trace=[]
    factory=Decoder if _decoder_factory is None else _decoder_factory
    with factory(path,expected) as d:
        ids=d.tokenizer.encode(text)
        require(len(ids)<=d.context,'prompt exceeds context')
        if trace:require(max_new_tokens*d.tokenizer.size<=MAX_TRACE_VALUES,'diagnostic trace budget')
        normal={i:piece for piece,(i,_) in d.tokenizer.normal.items()}
        logits=None;reason=None
        if stopped():reason='CANCELLED'
        elif len(ids)==d.context:reason='CONTEXT_LIMIT'
        else:
            for token in ids:
                if stopped():reason='CANCELLED';break
                logits=d.step(token)
        while reason is None:
            if stopped():reason='CANCELLED';break
            if len(selected)>=max_new_tokens:reason='TOKEN_LIMIT';break
            if len(ids)+len(emitted)>=d.context:reason='CONTEXT_LIMIT';break
            # np.argmax chooses the lowest ID on exact ties. No masking/sampling.
            token=int(np.argmax(logits));selected.append(token)
            if trace:logit_trace.append(logits.tolist())
            if token==d.tokenizer.eos:reason='EOS';break
            if token not in normal:reason='UNSUPPORTED_SPECIAL';break
            piece=normal[token].replace('▁',' ')
            if not piece or any(not 32<=ord(c)<=126 for c in piece):
                reason='UNSUPPORTED_PIECE';break
            emitted.append(token);pieces.append(piece)
            if on_token is not None:on_token(dict(index=len(emitted),token_id=token,piece=piece))
            # The final emitted token need not be evaluated unless another prediction is requested.
            if stopped():reason='CANCELLED';break
            if len(selected)>=max_new_tokens:reason='TOKEN_LIMIT';break
            if len(ids)+len(emitted)>=d.context:reason='CONTEXT_LIMIT';break
            logits=d.step(token)
        result=dict(status='EXPERIMENTAL_GENERATION' if not reason.startswith('UNSUPPORTED') else 'GENERATION_REFUSED',
                    scope='NOT_REAL_MODEL_QUALIFIED',strategy='GREEDY_LOWEST_ID_TIE',
                    prompt_ids=ids,selected_ids=selected,generated_ids=emitted,text=''.join(pieces),
                    stop_reason=reason,context_length=d.context,kv_positions=d.position,
                    resources=d.metrics(),wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu)
        if trace:result['logits']=logit_trace
        return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('brain');p.add_argument('--expected',required=True);p.add_argument('--prompt',required=True)
    p.add_argument('--max-new-tokens',type=int,default=32);p.add_argument('--stream',action='store_true')
    a=p.parse_args(argv)
    try:
        callback=(lambda event:print(json.dumps({'token':event}),file=sys.stderr,flush=True)) if a.stream else None
        result=generate(a.brain,a.expected,a.prompt,a.max_new_tokens,on_token=callback)
        print(json.dumps(result,ensure_ascii=True));return 2 if result['status']=='GENERATION_REFUSED' else 0
    except (DecoderError,OSError) as exc:
        print(json.dumps({'status':'REFUSED','reason':str(exc)}),file=sys.stderr);return 2
    except KeyboardInterrupt:return 130

if __name__=='__main__':sys.exit(main())

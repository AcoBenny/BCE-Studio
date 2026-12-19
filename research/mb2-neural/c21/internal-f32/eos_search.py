"""Bounded public prompt discovery for natural EOS, not hidden/evaluator data."""
import json,sys,numpy as np
from pathlib import Path
import studio_product as sp, llama_decoder as ld
BRAIN='2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
# Fixed independent public prompts, no forced logits/IDs, no training or threshold changes.
prompts=('The End.','The end.','THE END','End of story.','And they lived happily ever after. The end.','It was all a dream.','Then they went to sleep.','That was the end of the story.','They were happy forever.','The story is over.','Goodbye.','And that was that.')
brain=Path(sys.argv[1]);root=Path(sys.argv[2]);rows=[]
for i,prompt in enumerate(prompts):
    with ld.Decoder(brain,BRAIN) as d:
        ids=d.tokenizer.encode(prompt)
        for t in ids:logits=d.step(t)
        rank=int(np.count_nonzero(logits>logits[2]))+1
        rows.append(dict(case=i,prompt_tokens=len(ids),eos_rank=rank,greedy_eos=int(np.argmax(logits))==2))
    if rows[-1]['greedy_eos']:
        p=sp.Profile(root,'default')
        v=sp.load(p,brain,BRAIN);o=sp.run(p,brain,BRAIN,prompt,8,expected_profile=v['receipt']['profile_digest']);g=o['result'];rc=o['receipt']
        rows[-1]['confirmed_product_eos']=g['stop_reason']=='EOS' and g['selected_ids']==[2] and not g['generated_ids'] and rc['evaluated_count']==len(ids)
        break
print(json.dumps(dict(scope='INTERNAL_EOS_DISCOVERY',cases=rows,eos_confirmed=any(x.get('confirmed_product_eos',False) for x in rows)),indent=2))

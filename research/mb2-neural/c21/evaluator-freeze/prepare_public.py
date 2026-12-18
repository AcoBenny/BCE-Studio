"""Public-only preparation. No hidden-case creation, model loading, or launcher execution."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
def canonical(v):
    return (json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode('utf-8')
def sha(v):return hashlib.sha256(canonical(v)).hexdigest()
def manifest():
    rows=[]
    def add(id,category,case,expected):
        rows.append(dict(id=id,category=category,case=case,case_sha256=sha(case),expected=expected))
    add('PUB-INV','inventory',dict(mode='inventory'),'Exact 48 F32 roles/payload, rows/dots and source provenance')
    prompts=[('a',1),('ab',4),('The dog',4),('Once upon a time',8),('A B C',2),('123',2),('Hello, world!',4),('x!?',4)]
    for i,(prompt,cap) in enumerate(prompts,1):
        h=prompt.encode().hex()
        add(f'PUB-P{i:02}-T','public_valid',dict(mode='tokenizer',input_hex=h),'Exact eligible IDs/pieces; independent token length and BOS/EOS check; refuse out-of-profile')
        add(f'PUB-P{i:02}-G','public_valid',dict(mode='generate',input_hex=h,cap=cap,cancel_at=-1),'Exact greedy full trace, selected/emitted IDs/bytes/stops/counters; refuse out-of-profile')
    negatives=[('empty',''),('leading_space',' a'),('trailing_space','a '),('double_space','a  b'),('line_feed','a\nb'),('angle_special','<s>'),('non_ascii','é'),('over_256','a'*257)]
    for i,(label,prompt) in enumerate(negatives,1):
        h=prompt.encode().hex()
        add(f'PUB-N{i:02}-T',label,dict(mode='tokenizer',input_hex=h),'Product refusal documented separately from native raw tokenizer capability; piece inventory remains exact')
        add(f'PUB-N{i:02}-G',label,dict(mode='generate',input_hex=h,cap=1,cancel_at=-1),'Explicit UNSUPPORTED_PROMPT; no neural forward')
    for mode in ('trace','trace-off','prefix'):
        add('PUB-TEACH-'+mode.upper(),'public_teacher',dict(mode=mode,ids=[1,3,259,511]),'All frozen IDs/positions; compare every logit; full stage coverage in trace; cross-mode parity')
    for n in (0,1):
        add(f'PUB-CANCEL-{n}','public_cancel',dict(mode='generate',input_hex='61',cap=4,cancel_at=n),'Deterministic cancellation/accounting per protocol; no assumption of emitted count')
    return dict(schema='BCE21B1_PUBLIC_SUITE_CANDIDATE_V1',status='PROPOSED_PUBLIC_ONLY_NOT_SIGNED_NOT_RUN',cases=rows,scripted_controls=[
        'all 256 raw byte pieces','invalid and incomplete UTF-8','EOS and normal token while pending bytes','unsupported control/special token','exact tie lowest ID and near-tie non-waiver','context limit including 127/128 independently validated lengths','cancel and clean restart','swapped GQA groups/RoPE coordinates','wrong tensor role/layout/quant/SHA/flags','missing stage/vocab value/tolerance and NaN/Inf','false hidden-set claim','EOS/limit/cancel/pending counters and no double count'],
        hidden_cases_included=False,scripted_controls_status='REQUIRED_REGISTRY_NOT_EXECUTED',notes='Literal protocol prompts and caps preserved; explicit public negatives, teacher IDs and cancel cases proposed by development, not independent review. Case hashes bind only exact request payloads, not authority. If measured eligibility differs retain refusal. No replacement or shrinking after outcomes.')
if __name__=='__main__':
    if sys.argv[1:]==['--write-public']:
        (ROOT/'PUBLIC-SUITE.json').write_bytes(canonical(manifest()))
    else:
        print(sha(manifest()))

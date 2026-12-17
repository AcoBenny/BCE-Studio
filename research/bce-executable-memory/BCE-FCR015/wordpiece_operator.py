"""C8 WordPiece scalar composition, offline bounded runtime (no teacher)."""
import json,re,sys
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parent))
import open_review_operator as c7
from nli_operator import canonical,digest,require
MODES=('mean','weighted','consensus','first')
def segment(word,vocab):
    if type(word) is not str or not re.fullmatch('[a-z]{2,30}',word):return None
    parts=[];start=0
    while start<len(word):
        end=len(word)
        while end>start:
            token=('##' if start else '')+word[start:end]
            if token in vocab:break
            end-=1
        if end==start:return None
        parts.append(token);start=end
        if len(parts)>8:return None
    return parts
def validate(a):
    require(type(a) is dict and set(a)=={'schema','model','revision','weights','fit_sha256','table','mode','threshold','pieces'},'artifact fields')
    require(a['schema']=='BCE-WORDPIECE-1' and a['model']==c7.MODEL and (a['revision'],a['weights'])==c7.c6.SOURCES[c7.MODEL],'source identity')
    require(type(a['fit_sha256']) is str and re.fullmatch('[0-9a-f]{64}',a['fit_sha256']),'fit digest')
    require(a['mode'] in MODES and type(a['threshold']) is int and 1<=a['threshold']<=127,'composition')
    require(type(a['table']) is dict and 1<=len(a['table'])<=256,'fit table')
    for k,v in a['table'].items():require(type(k) is str and re.fullmatch('[a-z]{2,30}',k) and v in c7.LABELS,'fit cell')
    require(type(a['pieces']) is dict and 1<=len(a['pieces'])<=31000,'piece count')
    for k,v in a['pieces'].items():require(type(k) is str and re.fullmatch(r'(?:##)?[a-z]{1,30}',k) and type(v) is int and -127<=v<=127,'piece score')
    return a
def classify(a,w):
    if w in a['table']:return a['table'][w],'fit',[]
    parts=segment(w,a['pieces'])
    if parts is None:return None,'unknown',[]
    vals=[a['pieces'][p] for p in parts]
    if a['mode']=='first':score=vals[0]
    elif a['mode']=='weighted':
        lengths=[len(p.removeprefix('##')) for p in parts]
        score=sum(v*n for v,n in zip(vals,lengths))/sum(lengths)
    elif a['mode']=='consensus':
        strong=[v for v in vals if abs(v)>=a['threshold']]
        if not strong or any(v*strong[0]<=0 for v in strong):return None,'conflict',parts
        score=sum(vals)/len(vals)
        if score*strong[0]<=0:return None,'conflict',parts
    else:score=sum(vals)/len(vals)
    label=('positive' if score>0 else 'negative') if abs(score)>=a['threshold'] else None
    return label,a['mode'] if label else 'unknown',parts
def execute(a,packet):
    validate(a);require(type(packet) is dict and set(packet)=={'text'},'packet fields')
    ws=c7.words(packet['text'])
    evidence=[[w,*classify(a,w)] for w in (ws or [])]
    vals={e[1] for e in evidence};label=next(iter(vals)) if len(vals)==1 and None not in vals else None
    return dict(status='BOUNDED_HYPOTHESIS' if label else 'UNKNOWN',classification=label,truth=None,evidence=evidence,artifact_sha256=digest(a),scope='bounded English film-review subtoken consensus; external qualification required')
def run(artifact,packet,expected):
    a=validate(c7.read(artifact));require(type(expected) is str and digest(a)==expected,'artifact checksum')
    return execute(a,packet)
if __name__=='__main__':
    a=validate(c7.read(sys.argv[1]));require(digest(a)==sys.argv[3],'artifact checksum')
    p=c7.read(sys.argv[2]);require(type(p) is list and len(p)<=512,'batch bound')
    print(json.dumps([execute(a,x) for x in p]))

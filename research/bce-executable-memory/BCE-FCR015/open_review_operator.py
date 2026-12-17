"""C7 source-vocabulary transfer; stdlib-only runtime, no teacher/facts."""
import json,re,sys
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parent))
from nli_operator import canonical,digest,require
import review_operator as c6
DOMAIN=frozenset('film movie story plot acting performance performances cast script screenplay direction cinema picture production ending scenes'.split())
STOP=frozenset('the a an this that it was were is are felt seemed found i me my to in overall what how very really quite so and of for with looked thought think just absolutely simply truly totally rather'.split())
BLOCK=frozenset('not never no neither nor but however although despite except hardly barely scarcely without unless if might maybe could would should can yet or'.split())
MODEL='distilbert/distilbert-base-uncased-finetuned-sst-2-english'
LABELS=c6.LABELS
def words(text):
    if type(text) is not str or len(text)>200 or not re.fullmatch(r"[A-Za-z ,.!?]+",text):return None
    if '?' in text:return None
    tokens=re.findall('[a-z]+',text.lower())
    if not 2<=len(tokens)<=24 or not DOMAIN.intersection(tokens) or BLOCK.intersection(tokens):return None
    if text.count('.')+text.count('!')>2:return None
    fs=list(dict.fromkeys(x for x in tokens if x not in DOMAIN and x not in STOP))
    return fs if 1<=len(fs)<=3 and all(2<=len(x)<=30 for x in fs) else None
def read(path,limit=1048576):
    with Path(path).open('rb') as f:raw=f.read(limit+1)
    require(len(raw)<=limit,'file bound')
    return json.loads(raw)
def validate(a):
    require(type(a) is dict and set(a)=={'schema','model','revision','weights','fit_sha256','mode','table','threshold','scores'},'artifact fields')
    require(a['schema']=='BCE-OPEN-REVIEW-1' and a['model']==MODEL and (a['revision'],a['weights'])==c6.SOURCES[MODEL],'source identity')
    require(type(a['fit_sha256']) is str and re.fullmatch('[0-9a-f]{64}',a['fit_sha256']),'fit digest')
    require(a['mode'] in ('lexical','morph','projection') and type(a['table']) is dict and 1<=len(a['table'])<=256,'table')
    for k,v in a['table'].items():require(type(k) is str and re.fullmatch('[a-z]{2,30}',k) and v in LABELS,'label cell')
    require(type(a['threshold']) is int and 1<=a['threshold']<=127,'threshold')
    require(type(a['scores']) is dict and len(a['scores'])<=31000,'score table')
    for k,v in a['scores'].items():require(type(k) is str and re.fullmatch('[a-z]{2,30}',k) and type(v) is int and -127<=v<=127,'projection cell')
    require((a['mode']=='projection')==bool(a['scores']),'projection mode')
    return a
def ngrams(w):
    s='^'+w+'$'
    return {s[i:i+n] for n in (3,4) for i in range(len(s)-n+1)}
def classify_word(a,w):
    if w in a['table']:return a['table'][w],'fit'
    if a['mode']=='projection':
        s=a['scores'].get(w,0)
        if abs(s)>=a['threshold']:return ('positive' if s>0 else 'negative'),'projection'
    if a['mode']=='morph':
        g=ngrams(w);best={}
        for k,v in a['table'].items():
            h=ngrams(k);sim=round(127*len(g&h)/max(1,len(g|h)))
            best[v]=max(best.get(v,0),sim)
        ranked=sorted(best,key=lambda k:(-best[k],k))
        if len(ranked)==2 and best[ranked[0]]>=a['threshold'] and best[ranked[0]]-best[ranked[1]]>=16:return ranked[0],'morph'
    return None,'unknown'
def execute(a,packet):
    validate(a)
    require(type(packet) is dict and set(packet)=={'text'},'packet fields')
    ws=words(packet['text'])
    evidence=[[w,*classify_word(a,w)] for w in (ws or [])]
    vals={row[1] for row in evidence}
    label=next(iter(vals)) if len(vals)==1 and None not in vals else None
    return dict(status='BOUNDED_HYPOTHESIS' if label else 'UNKNOWN',classification=label,truth=None,evidence=evidence,artifact_sha256=digest(a),scope='bounded English film-review token consensus; external qualification required')
def run(artifact,packet,expected):
    a=validate(read(artifact));require(type(expected) is str and digest(a)==expected,'artifact checksum')
    return execute(a,packet)
if __name__=='__main__':
    a=validate(read(sys.argv[1]));require(digest(a)==sys.argv[3],'artifact checksum')
    p=read(sys.argv[2]);require(type(p) is list and len(p)<=512,'batch bound')
    print(json.dumps([execute(a,x) for x in p]))

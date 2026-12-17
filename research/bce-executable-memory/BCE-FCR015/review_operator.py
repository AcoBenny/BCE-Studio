"""C6 bounded review polarity operator; no model, internet or canonical truth."""
import json,re,sys
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parent))
from nli_operator import canonical,digest,read,require
SOURCES={
 'distilbert/distilbert-base-uncased-finetuned-sst-2-english':('714eb0fa89d2f80546fda750413ed43d93601a13','7c3919835e442510166d267fe7cbe847e0c51cd26d9ba07b89a57b952b49b8aa'),
 'kckdeepak/imdb-distilbert-sentiment-analysis':('94675963aeca2058c5f7977f61217dbfaf7a1a7d','dc368e5d087e29cca37fbcaa778a7f92a43326c3c4edbc658e5196963863ea0e')
}
LABELS=('negative','positive')
# Author-defined controlled syntax, not author-defined labels. No open-language claim.
TEMPLATES=('The film was {}.','The movie felt {}.','I found the story {}.','Overall, the movie was {}.','To me, the film was {}.','The story seemed {}.')
def features(text):
    if type(text) is not str or len(text)>160:return None
    for template in TEMPLATES:
        rx=re.escape(template).replace(r'\{\}',r'([a-z]{2,24})(?: and ([a-z]{2,24}))?')
        m=re.fullmatch(rx,text)
        if m:return tuple(x for x in m.groups() if x)
    return None
def validate(a):
    require(type(a) is dict and set(a)=={'schema','model','revision','weights','acquisition_sha256','table'},'artifact fields')
    require(a['schema']=='BCE-REVIEW-1' and type(a['model']) is str and a['model'] in SOURCES,'schema/source')
    require((a['revision'],a['weights'])==SOURCES[a['model']],'source identity')
    require(type(a['acquisition_sha256']) is str and re.fullmatch('[0-9a-f]{64}',a['acquisition_sha256']),'provenance')
    require(type(a['table']) is dict and 0<len(a['table'])<=128,'table bound')
    for k,v in a['table'].items():require(type(k) is str and re.fullmatch('[a-z]{2,24}',k) and v in LABELS,'invalid cell')
    return a
def execute(a,packet):
    validate(a)
    require(type(packet) is dict and set(packet)=={'text'},'packet contract')
    fs=features(packet['text'])
    evidence=[(k,a['table'].get(k)) for k in dict.fromkeys(fs or ())]
    vals={v for _,v in evidence}
    label=next(iter(vals)) if len(vals)==1 and None not in vals else None
    return dict(status='BOUNDED_HYPOTHESIS' if label else 'UNKNOWN',classification=label,truth=None,evidence=evidence,artifact_sha256=digest(a),scope='controlled English film-review polarity; external qualification receipt required')
def run(artifact,packet,expected):
    a=validate(read(artifact))
    require(type(expected) is str and digest(a)==expected,'artifact checksum')
    return execute(a,packet)
if __name__=='__main__':
    a=validate(read(sys.argv[1]));require(digest(a)==sys.argv[3],'artifact checksum')
    p=read(sys.argv[2]);require(type(p) is list and len(p)<=512,'batch bound')
    print(json.dumps([execute(a,x) for x in p]))

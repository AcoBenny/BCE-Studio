"""Only proposal-generation constraints change; frozen raw admission, tests and benchmark remain identical."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent/'BCE-013'
sys.path.insert(0,str(ROOT))
import pilot as original
import compiler as C

def branch(kind):
    q={'enum':['voltage','resistance','current','power']}
    empty={'const':''}
    props={'kind':{'const':kind},'predicate':q,'left':q if kind=='rule' else empty,
           'right':q if kind=='rule' else empty,'op':{'enum':['mul','div','add']} if kind=='rule' else empty,
           'entity':empty if kind=='rule' else {'type':'string'},'value':empty if kind=='rule' else {'type':'string'}}
    return {'type':'object','required':list(C.FIELDS),'additionalProperties':False,'properties':props}

C.SCHEMA={'anyOf':[branch('fact'),branch('rule')]}
C.SYSTEM=('Extract exactly ONE fact or rule from the given text, no tools. Return seven string fields: kind,predicate,left,right,op,entity,value. '
          'A fact has a specific entity and exact rational value; left,right,op MUST be empty strings. '
          'A general rule has output predicate, two input predicates and operation mul/div/add; entity and value MUST be empty strings, never names of quantities. '
          'Predicates: voltage,resistance,current,power. '
          'Example fact: "resistance of c9 is 5" => {"kind":"fact","predicate":"resistance","left":"","right":"","op":"","entity":"c9","value":"5"}. '
          'Example rule: "voltage equals resistance times current" => {"kind":"rule","predicate":"voltage","left":"resistance","right":"current","op":"mul","entity":"","value":""}. '
          'Extract the actual given text, not the examples; do not invent facts.')
# Same generic schema/prompt for both sources; no source ID, target answer or contract supplied.
if __name__=='__main__':
    print('BCE_RECOVERY_EXTRACTION',C.canon({'schema':C.SCHEMA,'system':C.SYSTEM,'raw_unmodified':True}),flush=True)
    original.main()

"""Private cross-mode parity; invoked only by bounded campaign."""
import sys
from pathlib import Path
import authority as a
sys.path.insert(0,str(a.ROOT/'reference-capture'));sys.path.insert(0,str(a.ROOT/'canonical-evaluation'))
import canonical_compare as m
import compare_capture as c
def main():
    a.need(len(sys.argv)==4,'three mode folders')
    captures={};ids=None
    for p in map(Path,sys.argv[1:]):
        case=a.parse(a.read(p/'case.json'));a.need(case['mode'] not in captures and (ids is None or ids==case['ids']),'same teacher schedule')
        ids=case['ids'];captures[case['mode']]=(c.read(p/'reference.jsonl'),c.read(p/'bce/capture.jsonl'))
    result=m.compare_campaign(captures,ids);a.need(result['comparison']=='MATCHED_THREE_MODES_ONLY','parity')
    print(a.canonical(result).decode(),end='')
if __name__=='__main__':main()

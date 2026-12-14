"""Bounded explicit demo/query over COG005; never a new proof engine."""
import argparse
import builtins
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from unittest.mock import patch


def main():
    p=argparse.ArgumentParser(); p.add_argument('--cog',type=Path,required=True); p.add_argument('--engine',type=Path,required=True); p.add_argument('--work',type=Path,required=True); p.add_argument('--lab',type=Path,required=True); p.add_argument('--mode',choices=('seed','query'),required=True)
    a=p.parse_args(); sys.path.insert(0,str(a.cog.resolve()))
    import cog005_product as P
    import cog003_pilot as pilot
    import cog002_native_bridge as B
    import qualify_native as Q
    import coordinator, mb6_native
    P.need(B.sha(a.engine)==B.ENGINE,'Motor BCE diferit')
    if a.mode=='seed':
        P.need(a.lab.parent==a.work.parent and a.lab.name=='demo-brain' and not a.lab.exists(),'Laborator demonstrativ nou obligatoriu')
        import cog004_resources as R
        s=P.observed(a.work,'demo-seed-preflight',[]); m,_=R.margins(s,engine=True)
        P.need(all(m[k] is not None and m[k]>=n for k,n in [('ram',512*R.MIB),('commit',512*R.MIB),('storage',16*R.MIB)]),'Resurse insuficiente')
        with ExitStack() as stack:
            for mod in (Q,coordinator,mb6_native): stack.enter_context(patch.object(mod,'ENGINE_SHA256',B.ENGINE))
            with Q.Lab(Q.initialize(a.lab),a.engine) as lab:
                Q.seed(lab,[[p,'pump',v] for p,v in [('voltage','12'),('resistance','3')]],('ohm-current','electrical-power'))
                revision=Q.binding(lab)[0]['revision']
        pilot.write(a.work/'seed-result.json',{'status':'DEMO_READY','revision':revision,'engine_sha256':B.ENGINE,'scope':'explicit synthetic facts only; not qualification'})
        return 0
    raw=sys.stdin.buffer.read(8193); P.need(len(raw)<=8192,'Question cap')
    request=json.loads(raw); P.need(type(request) is dict and set(request)=={'question'},'Question shape')
    q=request['question']; P.need(type(q) is str and 0<len(q.encode('utf-8'))<=512 and not any(c in q for c in '\r\n\x00'),'Question format')
    from adapters import translate
    lang=next((l for l in ('RO','EN') if translate({'language':l,'question':q,'facts':[]}) is not None),None)
    if lang is None:
        pilot.write(a.work/'product-result.json',{'status':'UNSUPPORTED','reason':'Întrebarea nu este încă în vocabularul cognitiv. Încearcă: Care este puterea circuitului pump?','native':'NOT_RUN','model_calls':0}); return 2
    responses=iter(['3',str(a.lab),q,lang])
    with patch.object(builtins,'input',lambda prompt='':next(responses)), patch.object(sys,'argv',[str(a.cog/'cog005_product.py'),'--engine',str(a.engine),'--work',str(a.work)]):
        return P.main()

if __name__=='__main__':
    try: raise SystemExit(main())
    except (ValueError,OSError,KeyError,TypeError,StopIteration,RuntimeError) as e:
        print('HOLD:',str(e)[:400]); raise SystemExit(2)

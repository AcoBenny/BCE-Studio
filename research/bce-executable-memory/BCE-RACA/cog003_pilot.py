"""One prospective real-model comparison and pending COG-002 native bridge pilot.
Requires an existing local llama-server, exact retained Windows EXE, staged sources.
No automatic build, download, endpoint discovery, model launch or retry.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
import cognitive_frames as F
import cog003_converter as C

HERE = Path(__file__).resolve().parent
QUESTIONS = ['For bus_a, give the current inferred from power and the second voltage.',
             'What is current2 of bus_zero?',
             'For bus_a, give the current inferred from power and the second voltage.']
ALLOWED = [['current2', 'bus_a', '?v'], ['current2', 'bus_zero', '?v']]
EXPECTED_GOALS = [ALLOWED[0], ALLOWED[1], ALLOWED[0]]
EXPECTED = ['8', None, '8']


def parse(q, lang):
    # Synthetic fixture parser only; production callers use MB4 translate/valid_goal.
    return ALLOWED[1] if lang == 'EN' and q == QUESTIONS[1] else None


def write(path, data):
    with path.open('xb') as f:
        f.write(F.canonical(data))


def pilot(args, *, make_model=None, native_runner=None):
    import cog002_native_bridge as B
    C.need(os.name == 'nt' and B.sha(args.engine) == B.ENGINE, 'retained Windows engine required')
    work = args.work.resolve()
    installed = (Path.home()/'AppData/Local/BCEStudio').resolve()
    C.need(not work.exists() and work.parent.is_dir() and not work.is_relative_to(HERE.parent)
           and not work.is_relative_to(installed) and not installed.is_relative_to(work), 'fresh disposable root required')
    C.need(re.fullmatch('[a-f0-9]{64}', args.model_sha256) is not None and 1 <= args.context <= 131072,
           'explicit model identity and context')
    # The model identity metadata is owner-declared, not remotely attested.
    model = C.LocalModel(args.port, args.model, args.timeout) if make_model is None else make_model(args)
    req = F.request(QUESTIONS, 'EN')
    work.mkdir()
    report = {'status':'HOLD','independent':'HOLD','native':'NOT_RUN','model_attempts':0,
              'model_identity':{'alias':args.model,'gguf_sha256':args.model_sha256,'quantization':args.quantization,
                                'server_version':args.server_version,'context':args.context,'origin':'owner-declared'},
              'request':req,'expected':EXPECTED,'native_engine_sha256':B.ENGINE}
    try:
        started = time.monotonic()
        prepared = C.prepare(req, parse, lambda g:g in ALLOWED, ALLOWED, model)
        report['prepared'] = prepared
        prepare_ms = (time.monotonic()-started)*1000
        write(work/'proposal.json',prepared)
        digest = prepared['intent']['proposal_sha256']
        print(json.dumps({'goals':prepared['intent']['goals'],'approval_sha256':digest}),flush=True)
        t = time.monotonic()
        approval = input('Confirm the exact mapping by entering its SHA-256, or leave empty to stop: ').strip()
        approval_ms = (time.monotonic()-t)*1000
        approved = C.approve(req, parse, lambda g:g in ALLOWED, ALLOWED, prepared, approval)
        C.need(approved['status']=='READY' and approved['goals']==EXPECTED_GOALS, 'fixture mapping differs')
        t=time.monotonic()
        # Executes the one still-pending COG-002 Windows demo, not training or a historical replay.
        native=(B.demo if native_runner is None else native_runner)(args.engine.resolve(),work/'native')
        report['native']=native['status']
        rendered=C.render(native,approved['goals'])
        native_ms=(time.monotonic()-t)*1000
        actual=[r['values'][0] if r['status']=='OK' and len(r['values'])==1 else None for r in rendered]
        C.need(actual==EXPECTED and [r['status'] for r in rendered]==['OK','UNKNOWN','OK'], 'native fixture mismatch')
        report['cognitive']={'answers':rendered,'cost':prepared['cost'],'native_cost':native['cost'],
                             'compute_wall_ms':prepare_ms+native_ms,'approval_wall_ms':approval_ms,
                             'end_to_end_wall_ms':prepare_ms+approval_ms+native_ms,'correct':True}
        # Same questions, same model and same facts/rules; baseline receives textual facts instead of typed intent.
        schema={'type':'object','additionalProperties':False,'required':['answers'],
                'properties':{'answers':{'type':'array','minItems':3,'maxItems':3,
                                        'items':{'anyOf':[{'type':'string','maxLength':64},{'type':'null'}]}}}}
        t=time.monotonic()
        baseline,cost=model.complete('Answer each question in order using only the supplied facts and rules. '
             'Return canonical rational strings, or null if undefined. Do not claim proof verification.',
             {'questions':QUESTIONS,'facts_text':'bus_a voltage=8 resistance=4 voltage2=2; bus_zero voltage=7 resistance=3 voltage2=0.',
              'rules_text':'current=voltage/resistance; power=voltage*current; current2=power/voltage2. Division by zero is undefined.'},schema)
        valid=type(baseline) is dict and set(baseline)=={'answers'} and type(baseline['answers']) is list and len(baseline['answers'])==3 and all(v is None or type(v) is str for v in baseline['answers'])
        report['baseline']={'answer':baseline,'cost':cost,'wall_ms':(time.monotonic()-t)*1000,
                            'schema_valid':valid,'correct':valid and baseline['answers']==EXPECTED}
        # One paired observation, no generalized benefit claim or warm-cache equivalence assertion.
        report['status']='PAIRED_OBSERVATION_COMPLETE'
    except (ValueError,OSError,KeyError,TypeError,EOFError) as exc:
        report['reason']=str(exc)[:400]
    finally:
        report['model_attempts']=model.attempts
        write(work/'result.json',report)
    print(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report['status']=='PAIRED_OBSERVATION_COMPLETE' else 2


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine',type=Path,required=True);p.add_argument('--work',type=Path,required=True)
    p.add_argument('--port',type=int,required=True);p.add_argument('--model',required=True)
    p.add_argument('--model-sha256',required=True);p.add_argument('--quantization',required=True)
    p.add_argument('--server-version',required=True);p.add_argument('--context',type=int,required=True)
    p.add_argument('--timeout',type=int,default=60)
    raise SystemExit(pilot(p.parse_args()))

"""Revision-bound executable symbol and counterexample records, derived only."""
import structural as R

def capture(binding, envelope, fold=None):
    R.need(envelope.get('complete') is True and envelope.get('compiled') is True
           and envelope.get('fallback_reason') is None,'Native plan not certified')
    d=envelope['descriptor']
    R.need(d['format']=='raca-plan-v1' and 0<len(d['steps'])<=8,'Plan descriptor')
    rules=[s['rule'] for s in d['steps'] if s['rule'] is not None]
    if fold is not None:
        R.need(fold.get('authority') is False and fold.get('status')=='PROVISIONAL'
               and set(fold['dependencies'])<=set(rules),'FOLD dependency mismatch')
    return {'format':R.FORMAT,'kind':'executable-plan','authority':False,'binding':binding,
            'symbol':R.identity(d),'descriptor':d,'fold_id':None if fold is None else fold['candidate_id']}

def load(path,binding):
    record=R.read_catalog(path,binding)
    R.need(record.get('kind')=='executable-plan' and record.get('symbol')==R.identity(record['descriptor']),
           'Invalid executable reference')
    return record

def refine(record,binding,envelope):
    """Assimilate a verified counterexample to applicability, not to truth.
    Exact revision-specific exception; never a negative fact or permanent exclusion.
    Caller has checked every fallback result with existing BCE verifier.
    """
    R.need(record['kind']=='executable-plan' and record['binding']!=binding
           and envelope.get('complete') is True and envelope.get('compiled') is False
           and isinstance(envelope.get('fallback_reason'),str),'No observed counterexample')
    return {'format':R.FORMAT,'kind':'plan-exception','authority':False,'binding':binding,
            'symbol':record['symbol'],'root':record['descriptor']['root'],
            'reason':envelope['fallback_reason']}

def route(record,binding,root):
    # The exception can only suppress an optimization, never exact MATCH.
    if record.get('kind')=='plan-exception' and record.get('authority') is False \
       and record.get('binding')==binding and record.get('root')==root:
        return 'direct'
    return 'certify'

"""COG-001: bounded cognitive interchange, not an LLM or a proof engine."""
import hashlib
import json

FORMAT = 'bce-cognitive-v1'
MAX_QUESTIONS = 24
MAX_BYTES = 16384
STATUSES = {'OK', 'UNKNOWN', 'REFUTED', 'CONFLICT', 'HOLD'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False).encode('ascii')


def identity(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_json(raw):
    require(isinstance(raw, bytes) and len(raw) <= MAX_BYTES, 'message byte cap')
    def pairs(items):
        out = {}
        for k, v in items:
            require(k not in out, 'duplicate JSON key')
            out[k] = v
        return out
    def invalid(_):
        raise ValueError('nonfinite JSON value')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=invalid)


def request(questions, language):
    require(language in ('RO', 'EN') and type(questions) is list
            and 0 < len(questions) <= MAX_QUESTIONS, 'request shape')
    require(all(type(q) is str and 0 < len(q.encode('utf-8')) <= 512 for q in questions),
            'question size')
    return {'format': FORMAT, 'language': language, 'questions': questions}


def model_request(req):
    """Prepare data/schema for an optional local model. Never call it here."""
    return {'request': req, 'request_sha256': identity(req), 'authority': False,
            'instruction': 'Map each question to one read-only typed BCE goal; never add facts or rules.',
            'proposal_schema': {'type': 'object', 'additionalProperties': False,
                'required': ['format', 'request_sha256', 'goals'],
                'properties': {'format': {'const': FORMAT},
                    'request_sha256': {'const': identity(req)},
                    'goals': {'type': 'array', 'minItems': len(req['questions']),
                        'maxItems': len(req['questions']), 'items': {'type': 'array',
                            'minItems': 3, 'maxItems': 3, 'items': {'type': 'string', 'maxLength': 64}}}}}}


def interpret(req, parse, valid, proposal=None, approved=None):
    """Untrusted model output is not an executable instruction or evidence.
    An explicit operator approval is bound to the exact proposed mapping."""
    goals = [parse(q, req['language']) for q in req['questions']]
    if all(g is not None and valid(g) for g in goals):
        require(proposal is None and approved is None, 'deterministic mapping does not use a proposal')
        origin = 'deterministic'
    elif proposal is None:
        return {'status': 'NEEDS_INTERPRETATION', 'model_request': model_request(req)}
    else:
        require(type(proposal) is dict and set(proposal) == {'format', 'request_sha256', 'goals'}
                and proposal['format'] == FORMAT and proposal['request_sha256'] == identity(req),
                'proposal binding/schema')
        goals = proposal['goals']
        require(type(goals) is list and len(goals) == len(req['questions'])
                and all(valid(g) for g in goals), 'proposal goals')
        # Do not let a proposal silently override the known subset of a mixed request.
        for q, goal in zip(req['questions'], goals, strict=True):
            known = parse(q, req['language'])
            require(known is None or known == goal, 'proposal changed deterministic goal')
        if approved is None:
            return {'status': 'NEEDS_APPROVAL', 'proposal_sha256': identity(proposal), 'goals': goals}
        require(approved == identity(proposal), 'operator approval mismatch')
        origin = 'operator-confirmed-model-proposal'
    return {'status': 'READY', 'request_sha256': identity(req), 'goals': goals,
            'origin': origin, 'authority': False}


def batch(intent, total_budget=20000):
    require(intent.get('status') == 'READY' and type(total_budget) is int
            and 1 <= total_budget <= 20000, 'batch scope')
    unique = []
    slots = []
    for goal in intent['goals']:
        if goal not in unique:
            unique.append(goal)
        slots.append(unique.index(goal))
    require(0 < len(unique) <= MAX_QUESTIONS and total_budget >= len(unique), 'batch budget')
    per_goal = min(800, total_budget // len(unique))
    return {'goals': unique, 'slots': slots, 'total_budget': total_budget, 'per_goal': per_goal,
            'logical_goals': len(slots), 'unique_goals': len(unique)}


def compact(intent, group, rows, binding):
    """Only called by the trusted native adapter after existing receipt checks.
    References address evidence carried alongside this packet, not hidden facts."""
    require(len(rows) == group['unique_goals'], 'partial native results')
    evidence = {}
    results = []
    for goal, row in zip(group['goals'], rows, strict=True):
        rec = row['receipt']
        require(rec['goal'] == goal and rec['binding'] == binding and rec['status'] in STATUSES
                and rec['verified'] is (rec['status'] == 'OK'), 'unbound native receipt')
        ref = identity(row)
        evidence[ref] = row
        results.append({'goal': goal, 'status': rec['status'],
                        'matches': rec['matches'] if rec['status'] == 'OK' else [],
                        'verified': rec['verified'], 'evidence_ref': ref})
    packet = {'format': FORMAT, 'request_sha256': intent['request_sha256'],
              'revision': binding['revision'], 'results': results, 'slots': group['slots'],
              'authority': 'native-receipts-only'}
    return packet, evidence

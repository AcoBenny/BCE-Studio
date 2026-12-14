"""COG-003: one local model proposal, typed approval, verified-context rendering.
The caller owns endpoint/model admission and the trusted BCE execution boundary.
No external HTTP, downloads, model launch, rule writes or retries.
"""
import http.client
import json
import time
import cognitive_frames as F

MAX_HTTP = 131072
MAX_TOKENS = 512


def need(ok, msg):
    F.require(ok, msg)


def bounded_json(raw, cap=MAX_HTTP):
    need(type(raw) is bytes and len(raw) <= cap, 'JSON byte cap')
    def pairs(xs):
        d = {}
        for k, v in xs:
            need(k not in d, 'duplicate JSON key')
            d[k] = v
        return d
    def invalid(_):
        raise ValueError('nonfinite JSON')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=invalid)


class LocalModel:
    """Explicitly admitted existing loopback llama-server; alias is not a weight attestation."""
    def __init__(self, port, model, timeout=60):
        need(type(port) is int and 1 <= port <= 65535, 'local port')
        need(type(model) is str and 0 < len(model) <= 128 and model.isprintable(), 'model alias')
        need(type(timeout) is int and 1 <= timeout <= 120, 'time cap')
        self.port, self.model, self.timeout = port, model, timeout
        self.attempts = 0

    def complete(self, instruction, data, schema):
        body = F.canonical({'model': self.model, 'messages': [
            {'role': 'system', 'content': instruction},
            {'role': 'user', 'content': F.canonical(data).decode('ascii')}],
            'stream': False, 'temperature': 0, 'max_tokens': MAX_TOKENS,
            'cache_prompt': False, 'response_format': {'type': 'json_object', 'schema': schema}})
        need(len(body) <= MAX_HTTP, 'model request cap')
        started = time.monotonic(); deadline = started + self.timeout
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=self.timeout)
        self.attempts += 1
        try:
            c.request('POST', '/v1/chat/completions', body=body,
                      headers={'Content-Type': 'application/json', 'Connection': 'close'})
            res = c.getresponse()
            need(res.status == 200 and res.getheader('Content-Type', '').split(';')[0].strip().lower() == 'application/json', 'local HTTP HOLD')
            size = res.getheader('Content-Length')
            need(size is None or 0 <= int(size) <= MAX_HTTP, 'response size')
            # Socket timeouts bound inactivity; check wall at every chunk boundary.
            # This is not a hard server-side cancellation guarantee.
            chunks = bytearray()
            while True:
                need(time.monotonic() < deadline, 'model wall limit')
                b = res.read1(min(4096, MAX_HTTP + 1 - len(chunks)))
                if not b:
                    break
                chunks.extend(b)
                need(len(chunks) <= MAX_HTTP, 'response cap')
            need(time.monotonic() <= deadline, 'model wall limit')
            obj = bounded_json(bytes(chunks))
        finally:
            c.close()
        need(obj.get('model') == self.model, 'model alias mismatch')
        choices = obj['choices']
        need(type(choices) is list and len(choices) == 1, 'completion count')
        ch = choices[0]; msg = ch['message']
        need(ch['finish_reason'] == 'stop' and msg.get('role') == 'assistant'
             and not msg.get('tool_calls') and not msg.get('function_call')
             and type(msg.get('content')) is str, 'incomplete or non-data completion')
        data = bounded_json(msg['content'].encode('utf-8'), F.MAX_BYTES)
        usage = obj.get('usage') or {}
        def count(v):
            return v if type(v) is int and v >= 0 else None
        p, q, total = (count(usage.get(k)) for k in ('prompt_tokens','completion_tokens','total_tokens'))
        need(q is None or q <= MAX_TOKENS, 'completion token cap')
        need(None in (p,q,total) or p+q == total, 'usage mismatch')
        details = usage.get('prompt_tokens_details') or {}
        return data, {'model': self.model, 'model_calls': 1, 'prompt_tokens': p,
                      'completion_tokens': q, 'total_tokens': total,
                      'cached_prompt_tokens': count(details.get('cached_tokens')),
                      'request_bytes': len(body), 'response_bytes': len(chunks),
                      'wall_ms': (time.monotonic()-started)*1000,
                      'cache_prompt_requested': False, 'server_identity': 'response-alias-only'}


def prepare(req, parse, valid, allowed, model=None):
    """Only distinct unsupported questions go to the model; approval binds the full request."""
    need(req == F.request(req['questions'], req['language']), 'request shape')
    need(type(allowed) is list and 0 < len(allowed) <= 64 and all(valid(g) for g in allowed)
         and len({F.identity(g) for g in allowed}) == len(allowed), 'goal allowlist')
    permitted = lambda g: g in allowed and valid(g)
    known = [parse(q, req['language']) for q in req['questions']]
    need(all(g is None or permitted(g) for g in known), 'known goal outside allowlist')
    if all(g is not None for g in known):
        return {'intent': F.interpret(req, parse, permitted), 'proposal': None,
                'cost': {'model_calls': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0}}
    unknown = list(dict.fromkeys(q for q,g in zip(req['questions'],known,strict=True) if g is None))
    if model is None:
        return {'intent': F.interpret(req, parse, permitted), 'proposal': None,
                'cost': {'model_calls': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0}}
    contract = F.model_request(F.request(unknown, req['language']))
    # Host binds the digest; the model need not reproduce cryptographic IDs.
    schema = {'type':'object','additionalProperties':False,'required':['indices'],
              'properties': {'indices': {'type':'array','minItems':len(unknown),'maxItems':len(unknown),
                                          'items': {'type':'integer','minimum':0,'maximum':len(allowed)-1}}}}
    mapping, cost = model.complete(contract['instruction']+' Return only the zero-based allowed goal index for each question, in order.',
                                  {'language':req['language'],'questions':unknown,'allowed_goals':allowed},schema)
    need(type(mapping) is dict and set(mapping) == {'indices'} and type(mapping['indices']) is list
         and len(mapping['indices']) == len(unknown)
         and all(type(i) is int and 0 <= i < len(allowed) for i in mapping['indices']), 'invalid model mapping')
    by_question = dict(zip(unknown, (allowed[i] for i in mapping['indices']), strict=True))
    proposal = {'format':F.FORMAT,'request_sha256':F.identity(req),
                'goals':[g if g is not None else by_question[q] for q,g in zip(req['questions'],known,strict=True)]}
    intent = F.interpret(req, parse, permitted, proposal)
    return {'intent':intent,'proposal':proposal,'cost':{**cost,'distinct_model_questions':len(unknown),
             'logical_unknown_questions':sum(g is None for g in known)}}


def approve(req, parse, valid, allowed, prepared, digest=None):
    proposal = prepared['proposal']
    need(proposal is None or digest is not None, 'operator confirmation required')
    return F.interpret(req, parse, lambda g: g in allowed and valid(g), proposal, digest)


def render(trusted, expected_goals):
    """Only for in-process results from the trusted native adapter, never model/file authority.
    Verify transport binding and content addresses, not a replacement for Q.receipt.
    """
    need(trusted['status'] in ('COMPLETE','PASS_NATIVE_LINK'), 'native route HOLD')
    packet = trusted['context']['result_packet'] if 'context' in trusted else trusted['packet']
    binding, evidence = trusted['binding'], trusted['evidence']
    need(packet['format'] == F.FORMAT and packet['authority'] == 'native-receipts-only'
         and packet['revision'] == binding['revision'], 'context binding')
    results = packet['results']; slots = packet['slots']
    need(len(slots) == len(expected_goals) and all(type(i) is int and 0 <= i < len(results) for i in slots)
         and set(slots) == set(range(len(results))), 'slot mapping')
    for r in results:
        ref = r['evidence_ref']; row = evidence[ref]; rec = row['receipt']
        need(F.identity(row) == ref and rec['binding'] == binding and rec['goal'] == r['goal']
             and rec['status'] == r['status'] and rec['verified'] is r['verified']
             and r['status'] in F.STATUSES and r['verified'] is (r['status']=='OK')
             and (rec['matches'] if r['verified'] else []) == r['matches'], 'evidence drift')
    ordered = [results[i] for i in slots]
    need([r['goal'] for r in ordered] == expected_goals, 'approved goals differ')
    # Numeric facts never regenerated by the model; repeated slots share proof refs.
    return [{'goal':r['goal'],'status':r['status'],'values':[m[2] for m in r['matches']],
             'verified':r['verified'],'evidence_ref':r['evidence_ref']} for r in ordered]

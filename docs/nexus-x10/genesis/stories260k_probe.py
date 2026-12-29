"""G16.5: opt-in, exact C21 trained-model probe only; never product authority.

No downloader, changed fixture allowlist, host override, general model route,
redistribution, or reference qualification. Caller owns private temporary custody.
"""
import hashlib
import json
from pathlib import Path
import stat
import sys
import time

import atlas_c17 as a

m = a.memory
SOURCE = '047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b'
MAP = '06594005045a272cff33ec5117e7a5ccb5c60847ddfbf32828746d0132eca6f0'
BRAIN = '2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875'
MANIFEST = '7e2be135b904c5f8249af7e219ff48dac9533712e934b59c27d6e52b2de29792'
RIGHTS = '49543eb469ca1c7047b82d382fa0401812338488e1dda19a5ffb231724e09ebf'
SOURCE_BYTES = 1185376
BRAIN_BYTES = 1192523
PROMPT = 'Once upon a time'
LIMIT = 4
ARRAY = 4 * 1024**2
need = m.need


def source_check(path):
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink == 1
         and not getattr(s, 'st_file_attributes', 0) & 0x400
         and s.st_size == SOURCE_BYTES, 'HOLD_STORIES_SOURCE_SIZE_OR_TYPE')
    with a.atlas.Atlas(path, SOURCE, MAP) as view:
        nodes = view.dependencies('logits')
        need(len(nodes) == 13 and len({t for n in nodes for t in n.tensors}) == 48,
             'HOLD_STORIES_DEPENDENCIES')
        view.verify_current()
    return dict(source_bytes=SOURCE_BYTES, source_sha256=SOURCE, map_sha256=MAP,
                tensors=48, macros=13, authority=False)


class StoriesReader(m.bc.BrainReader):
    def _bind(self, path, f, *, expected, authenticated, ledger):
        need(expected == BRAIN and not authenticated
             and m.bc.gg._file_identity(f)[2] == BRAIN_BYTES, 'HOLD_STORIES_ARTIFACT_SIZE')
        super()._bind(path, f, expected=expected, authenticated=authenticated, ledger=ledger)
        need(self.manifest['source_sha256'] == SOURCE
             and hashlib.sha256(m.bc.canonical(self.manifest)).hexdigest() == MANIFEST,
             'HOLD_STORIES_MANIFEST')


def _provider():
    return hashlib.sha256(m.canonical([a._provider_id(), m.sha(Path(__file__).resolve())])).hexdigest()


def run(source, work, *, authorize=False):
    report = dict(status='NOT_RUN_NOT_AUTHORIZED', authority=False,
                  trained_model_qualification='NOT_QUALIFIED', reference='HOLD_REFERENCE',
                  physical_ssd='UNOBSERVED', product_decision='NO_CHANGE', dispatches=0)
    if authorize is not True:
        return report
    made = []
    phase = 'SOURCE'
    try:
        a.verify_sources()
        source, work = Path(source).absolute(), Path(work).absolute()
        need(source.parent == work and work.is_dir(), 'HOLD_STORIES_PRIVATE_LAYOUT')
        report['source'] = source_check(source)
        phase = 'ACTUAL_HOST'
        get_host = lambda: a.placement.capture_host(work, work)
        initial = get_host()
        a._fit(initial, ARRAY, False)
        phase = 'ORIGINAL_CONVERSION'
        # Existing product's local-only conversion grant is not inference
        # authority; G16.5 separately authorizes this exact private probe.
        sys.path.insert(0, str(m.FCR))
        try:
            import studio_product as sp
            import studio_rights as sr
            need(Path(sp.__file__).resolve() == m.FCR/'studio_product.py'
                 and Path(sr.__file__).resolve() == m.FCR/'studio_rights.py', 'HOLD_STORIES_CONVERTER_PATH')
            profile = sp.Profile(work/'profiles', 'stories')
            profile.create()
            i = sp.inspect(profile, source)
            need(i['sha256'] == SOURCE and i['source_bytes'] == SOURCE_BYTES
                 and i['decoder_status'] == 'SCHEMA_PASS'
                 and i['rights_evidence_digest'] == RIGHTS
                 and i['rights_scope'] == 'LOCAL_CONVERT_ONLY', 'HOLD_STORIES_RIGHTS_OR_SCHEMA')
            config = sp.key(profile.config())
            grant = sp.confirm_rights(profile, source, SOURCE, RIGHTS, sr.ATTESTATION,
                                      expected_profile=config, expected_plan=i['plan_id'],
                                      expected_inventory=i['inventory_id'])
            need(grant['rights_status'] == 'LOCAL_RIGHTS_CONFIRMED', 'HOLD_STORIES_RIGHTS')
            brain = work/'stories.bcebrain'
            c = sp.convert(profile, source, brain, SOURCE, expected_profile=config,
                           expected_rights=grant['rights_grant_id'])
            report['conversion'] = dict(status=c['status'], sha256=c['sha256'],
                                        bytes=c['bytes'], manifest_sha256=c['manifest_sha256'])
            need(c['sha256'] == BRAIN and c['bytes'] == BRAIN_BYTES
                 and c['manifest_sha256'] == MANIFEST, 'HOLD_STORIES_HISTORICAL_BRAIN_REVISION')
            v = sp.validate(profile, brain, BRAIN)
            need(v['status'] == 'DECODER_SCHEMA_PASS' and v['source_sha256'] == SOURCE,
                 'HOLD_STORIES_DECODER_SCHEMA')
        finally:
            sys.path.pop(0)
        phase = 'LIVE_ADMISSION'
        initial = get_host()
        plan = a._fit(initial, ARRAY, False)
        binding = a.Binding(BRAIN, SOURCE, MAP, a.RUNTIME)
        need(binding.valid() and not binding.fixture(), 'HOLD_STORIES_BINDING')
        provider = _provider()
        def factory(path, expected):
            need(expected == BRAIN, 'HOLD_STORIES_ARTIFACT')
            d = a._Decoder(path, binding, initial, plan, get_host, fixture=False,
                           project_declared_model=False, prompt=PROMPT, limit=LIMIT,
                           cache_bytes=0, read_ahead_cap=4, provider_sha256=provider)
            # Replace only the *unopened* fixture reader in this separate route.
            need(d.reader.closed, 'HOLD_STORIES_READER_ALREADY_OPEN')
            d.reader = StoriesReader(path, BRAIN)
            made.append(d)
            return d
        phase = 'LIVE_TRACE'
        start = time.perf_counter_ns()
        g = m.ng.generate(brain, BRAIN, PROMPT, LIMIT, _decoder_factory=factory)
        need(len(made) == 1, 'HOLD_STORIES_SESSION')
        d = made[0]
        o = d.observation(g['resources'])
        a.verify_sources()
        need(d.plan is not None and _provider() == provider and a._released(d)
             and o['released'] is True, 'HOLD_STORIES_RELEASE_OR_IDENTITY')
        need(o['forward_steps'] > 0 and o['raw_bytes'] > 0 and o['mat_calls'] > 0,
             'HOLD_STORIES_NO_CONSUMER')
        report['dispatches'] = 1
        o.pop('samples')
        report.update(observations=o, map=d.map_summary, mapped_event_count=d.mapped_events,
                      binding=dict(artifact_sha256=BRAIN, source_sha256=SOURCE, map_sha256=MAP,
                                   manifest_sha256=MANIFEST, provider_sha256=provider,
                                   runtime_sha256=a.RUNTIME, role=binding.role, session=d.session),
                      host=d.plan['host_budget_observed'], allocated_kv_array_bytes=d.allocated_kv_bytes,
                      stop=g['stop_reason'], generated_tokens=len(g['generated_ids']),
                      output_sha256=hashlib.sha256(m.canonical({k:g[k] for k in
                          ('prompt_ids','selected_ids','generated_ids','text','stop_reason')})).hexdigest(),
                      end_to_end_ns=time.perf_counter_ns()-start,
                      status='OBSERVED_SCOPED_TRAINED_C17' if g['status']=='EXPERIMENTAL_GENERATION'
                          and g['generated_ids'] else 'HOLD_STORIES_COMPLETION',
                      release='READER_KV_CACHE_RELEASED', physical_ssd='UNOBSERVED')
    except Exception as exc:
        report.update(status='HOLD_STORIES_'+phase, failure=a._failure(exc))
        if made:
            report['dispatches'] = None if made[0].attempted_forward else 0
            report['release'] = 'READER_KV_CACHE_RELEASED' if a._released(made[0]) else 'UNVERIFIED'
    return report


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(2)
    result = run(Path(sys.argv[1]), Path(sys.argv[2]), authorize=True)
    print('G165_RESULT='+json.dumps(result, sort_keys=True), flush=True)

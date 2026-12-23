"""AR08a affected Arena/Alpha resource projection; original governor unchanged."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

import test_ar06_handoff as ar6
import arena_converter as ac
import launch

sys.path.insert(0,str(Path(__file__).parent/'alpha'))
import telemetry
import diagnostic

sp=ar6.sp
PROMPT=dict(prompt='ab',limit=3,persist=False)

class AR08(unittest.TestCase):
    # Reuse the AR06 supervised HTTP harness, not its test methods.
    setUp=ar6.AR06.setUp
    serving=ar6.AR06.serving
    request=ar6.AR06.request
    token=ar6.AR06.token

    def test_existing_conversion_and_neural_observation_through_http(self):
        with self.serving(self.config) as (session,port):
            token=self.token(port)
            i=self.request(port,'/converter/inspect',token,{})
            g=self.request(port,'/converter/confirm-rights',token,dict(inspection=i['inspection'],evidence=i['rights_evidence_digest'],attestation=sp.rights.ATTESTATION))
            out=self.request(port,'/converter/convert',token,dict(inspection=g['inspection'],grant=g['rights_grant_id'],confirm=True))
            self.assertEqual(out['brain_sha256'],sp.FIXTURE_SHA)
            self.assertEqual(out['receipt']['resource_plan']['scope'],'REFERENCE_REQUEST_ESTIMATE_NOT_RSS_CAP')
            self.check_measured(out)
            c17=session.prepare_brain('c17');hybrid=session.prepare_brain('hybrid')
        self.source.unlink()
        for config in (c17,hybrid):
            config['create']=True
            with self.serving(config) as (_,port):
                token=self.token(port)
                if config is hybrid:self.request(port,'/converter/activate',token,{'confirm':True})
                out=self.request(port,'/converter/run',token,PROMPT)
                self.check_measured(out)
                self.assertEqual(out['receipt']['resource_plan']['scope'],'EXACT_REQUEST_ESTIMATE_NOT_RSS_CAP')
                self.assertEqual(out['result']['selected_ids'],[9,3,5])
                self.assertIsNone(out['truth'])
                op=diagnostic.operation_evidence(out,1.0)
                self.assertEqual(op['product_resources'],out['product_resources'])
                self.assertGreater(op['evaluated_positions'],0)
                if config is hybrid:
                    for _ in range(2):self.request(port,'/converter/run',token,dict(PROMPT,persist=True))
                    hit=self.request(port,'/converter/run',token,dict(PROMPT,persist=True))
                    self.assertEqual(hit['route'],'EXACT_NEURAL_REUSE')
                    self.check_measured(hit)
                    evidence=diagnostic.operation_evidence(hit,1.0)
                    self.assertEqual(evidence['evaluated_positions'],0)
                    self.assertEqual(evidence['evaluated_positions_per_request_second'],0)
                    self.assertEqual(evidence['selected_tokens'],3)
        self.assertEqual(hashlib.sha256(self.target.read_bytes()).hexdigest(),sp.FIXTURE_SHA)

    def check_measured(self,out):
        observed=out['product_resources']
        self.assertEqual(observed['scope'],'WHOLE_PROCESS_BEFORE_AFTER_NOT_OPERATION_PEAK')
        self.assertEqual(observed['io_scope'],'OS_PROCESS_COUNTERS_NOT_PHYSICAL_SSD')
        self.assertGreaterEqual(observed['wall_seconds'],0)
        self.assertGreaterEqual(observed['cpu_seconds'],0)
        if sys.platform.startswith('linux'):
            self.assertGreater(observed['process_before']['VmRSS'],0)
            self.assertGreater(observed['process_after']['VmHWM'],0)
        self.assertEqual(observed,ac.measured_resources(observed))

    def test_projection_and_missing_metrics(self):
        raw={'wall_seconds':.4,'cpu_seconds':float('nan'),'scope':'fake scope',
             'process_before':{'VmRSS':1024,'privateBytes':True,'user_path':'secret'},
             'process_after':{'VmHWM':2048,'read_bytes':-1,'loadPercent':101},
             'prompt':'secret'}
        out=ac.measured_resources(raw)
        self.assertEqual(out['process_before'],{'VmRSS':1024})
        self.assertEqual(out['process_after'],{'VmHWM':2048})
        self.assertNotIn('cpu_seconds',out)
        self.assertNotIn('secret',json.dumps(out))
        self.assertIsNone(ac.measured_resources({'scope':'fake'}))
        op=diagnostic.operation_evidence({'receipt':{'evaluated_count':None},'result':{'selected_ids':[1]}},.1)
        self.assertNotIn('evaluated_positions_per_request_second',op)
        self.assertIn('not decoder',op['selected_rate_scope'])

    def test_existing_governor_refuses_pressure_without_writes(self):
        fixture=launch.REPO/'research/mb2-neural/c15/tiny-mixed.bcebrain'
        with ac.session(self.workspace,'c17','alpha',True,1,sp,fixture,sp.FIXTURE_SHA) as profile:
            adapter=ac.Adapter('c17',sp,profile,fixture,sp.FIXTURE_SHA,sp.receipt.redact)
            original=(profile.path/'config.json').read_bytes()
            with patch.object(sp,'available_ram',return_value=0):
                with self.assertRaises(ValueError) as err:adapter.call('run',PROMPT)
            self.assertEqual(err.exception.receipt['reason_code'],'LIMIT_EXCEEDED')
            self.assertEqual((profile.path/'config.json').read_bytes(),original)
            self.assertFalse(profile.db.exists())

    def test_existing_sampler_page_fault_counters_and_missing(self):
        sample=telemetry.process_sample(os.getpid())
        if sys.platform.startswith('linux'):
            self.assertEqual(sample['page_faults_total'],sample['page_faults_minor']+sample['page_faults_major'])
            self.assertIn('process_storage_read_bytes',sample)
            self.assertIn('rss_file_bytes',sample)
        s=telemetry.Sampler(os.getpid(),interval=.05,max_samples=3).start()
        time.sleep(.16);out=s.stop()
        self.assertLessEqual(out['samples'],3)
        self.assertIn('page_faults_total',out['columns'])
        self.assertIn('process_storage_read_bytes',out['columns'])
        self.assertEqual(out['physical_ssd_io'],'UNAVAILABLE')
        self.assertEqual(out['gpu_process_vram'],'UNAVAILABLE')

if __name__=='__main__':unittest.main(verbosity=2)

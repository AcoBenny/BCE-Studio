import json
import unittest
from atlas_diagnostic import cpu_predicates, job_predicates

class PredicateTests(unittest.TestCase):
    def host(self, digest="a"*64, model=None):
        return dict(cpu_hardware_sha256=digest, volume_sha256="b"*64,
                    cpu=dict(model=model or ["private CPU"], architecture="AMD64", logical_cpus=2),
                    os=dict(system="Windows"), ram=dict(total_bytes=32))

    def test_equal_host(self):
        a,b=self.host(),self.host()
        r=cpu_predicates(a,b,("c"*64,"c"*64))
        self.assertTrue(r["digest_equal"] and r["host_id_equal"] and r["model_equal"])
        self.assertNotIn("private CPU",json.dumps(r))
        self.assertNotIn("c"*64,json.dumps(r))

    def test_missing_and_mismatch(self):
        a,b=self.host(),self.host(None,["other"])
        r=cpu_predicates(a,b,("c"*64,None))
        self.assertTrue(r["model_digest_valid"])
        self.assertFalse(r["work_digest_valid"] or r["digest_equal"] or r["host_id_equal"] or r["model_equal"])

    def test_job_exact(self):
        r=job_predicates(dict(active_processes=1, job_limit_bytes=8, private_bytes=8,
                              peak_job_commit_bytes=8),8)
        self.assertTrue(all(r[k] for k in ("active_one","exact_cap","private_in_cap","peak_in_cap")))

    def test_job_rejects_each_condition(self):
        r=job_predicates(dict(active_processes=0, job_limit_bytes=7, private_bytes=0,
                              peak_job_commit_bytes=9),8)
        self.assertFalse(any(r[k] for k in ("active_one","exact_cap","private_in_cap","peak_in_cap")))

if __name__ == "__main__":
    unittest.main()

"""Focused local guard checks only; no model download or server startup."""
import unittest
from unittest.mock import patch, MagicMock
import os
import real_model_probe as r


class RealModelGuardTests(unittest.TestCase):
    def test_exact_pins(self):
        self.assertEqual(r.MODEL_LIMIT,150_000_000)
        self.assertIn(r.MODEL_REV,r.MODEL_URL)
        self.assertRegex(r.MODEL_SHA,r"^[0-9a-f]{64}$")
        self.assertEqual(r.native.TAG,"b13667")
        self.assertIn("--no-warmup",r.FLAGS)
        self.assertIn("--offline",r.FLAGS)
        self.assertNotIn("--no-mmap",r.FLAGS)
        self.assertIn("--load-mode",r.FLAGS)
        self.assertIn("--lazy-mode",r.FLAGS)
        self.assertIn("--fit",r.FLAGS)
        self.assertEqual(r.JOB_LIMIT,2*1024**3)

    def test_get_only_and_loopback(self):
        with patch.object(r.http.client,"HTTPConnection") as factory:
            conn=factory.return_value
            conn.getresponse.return_value.status=200
            conn.getresponse.return_value.read.return_value=b'{}'
            self.assertEqual(r.get(12345,"secret","/health"),(200,b'{}'))
            factory.assert_called_once_with("127.0.0.1",12345,timeout=2)
            conn.request.assert_called_once_with("GET","/health",headers={"Authorization":"Bearer secret"})
            conn.close.assert_called_once()
            for path in ("/completion","/v1/chat/completions","/embedding","/health?x=1"):
                with self.assertRaisesRegex(ValueError,"HOLD_METADATA_REQUEST"):
                    r.get(12345,"secret",path)

    def test_reply_bound_and_http(self):
        with patch.object(r.http.client,"HTTPConnection") as factory:
            conn=factory.return_value
            conn.getresponse.return_value.read.return_value=b"x"*(r.MAX_REPLY+1)
            with self.assertRaisesRegex(ValueError,"HOLD_METADATA_REPLY_SIZE"):
                r.get(12345,"secret","/health")
            conn.close.assert_called_once()
        with self.assertRaisesRegex(ValueError,"HOLD_METADATA_HTTP"):
            r.json_reply(503,b'{}')

    def test_model_alias_exact(self):
        self.assertEqual(r.loaded_model({"data":[{"id":r.ALIAS,"meta":{"n_params":123,"size":"bad"}}]}),{"n_params":123})
        for payload in ({"data":[]},{"data":[{"id":"wrong"}]},{"data":[{"id":r.ALIAS},{"id":r.ALIAS}]}):
            with self.assertRaisesRegex(ValueError,"HOLD_MODEL_ALIAS"):
                r.loaded_model(payload)

    def test_token_counters(self):
        self.assertEqual(r.counters(200,b"llamacpp:tokens_predicted_total 0\nllamacpp:prompt_tokens_total 0\n")["status"],"OBSERVED_ZERO")
        self.assertEqual(r.counters(404,b"")["status"],"NOT_EXPOSED")
        self.assertEqual(r.counters(200,b"other 10")["status"],"NOT_EXPOSED")
        with self.assertRaisesRegex(ValueError,"HOLD_NONZERO_TOKEN_COUNTER"):
            r.counters(200,b"llamacpp:tokens_predicted_total 1")

    def test_environment_isolation(self):
        with patch.dict(os.environ,{"LLAMA_ARG_MODEL":"bad","GGML_TEST":"bad","HF_TOKEN":"secret","HTTPS_PROXY":"bad","PATH":"ok"},clear=True):
            self.assertEqual(r.environment("empty"),{"PATH":"ok","LLAMA_CACHE":"empty","HF_HOME":"empty"})

    def test_option_check_names_and_parser_only(self):
        help_output=MagicMock(stdout=" ".join(r.FLAGS).encode())
        with patch.object(r.subprocess,"run",side_effect=[help_output,MagicMock()]) as run:
            self.assertEqual(r.check_options("server","folder",{})["status"],"PINNED_RUNTIME_OPTIONS_PASS")
            self.assertEqual(run.call_args_list[1].args[0],["server",*r.LOAD_FLAGS,"--version"])
        with patch.object(r.subprocess,"run",return_value=MagicMock(
                stdout=" ".join(x for x in r.FLAGS if x!="--fit").encode()+b" --fit-target")) as run:
            with self.assertRaisesRegex(ValueError,"HOLD_RUNTIME_OPTIONS:--fit"):
                r.check_options("server","folder",{})
            run.assert_called_once()

    def test_pre_acquisition_host_reserve_rejects_insufficient(self):
        with patch.object(r,"host_memory",return_value={"ram_total":16*r.h.GIB,"ram":r.h.GIB,"commit":8*r.h.GIB}):
            with self.assertRaisesRegex(ValueError,"HOLD_HOST_RESERVE"):
                r.require_host_reserve()

    def test_pre_acquisition_job_guard_releases_owned_child(self):
        with patch.object(r,"require_host_reserve",return_value={"ram":8*r.h.GIB}), \
                patch.object(r,"WinJob") as job_type, patch.object(r.subprocess,"Popen") as start:
            job=job_type.return_value
            job.sample.return_value={"active_processes":1,"job_limit_bytes":r.JOB_LIMIT,"peak_job_commit_bytes":1}
            job.limits.return_value.BasicLimitInformation.ActiveProcessLimit=1
            job.kill.return_value=True;job.active.return_value=0
            proc=start.return_value;proc.poll.return_value=0
            result=r.host_guard_preflight()
            self.assertEqual(result["status"],"HOST_JOB_GUARD_PASS")
            self.assertEqual(result["active_processes_after"],0)
            job.assign.assert_called_once_with(proc.pid)
            job.kill.assert_called_once_with(job.handle,0)
            job.close.assert_called_once_with()
            self.assertEqual(start.call_args.args[0][-1],"import time; time.sleep(20)")
            self.assertEqual(result["model_loads"],0)

    def test_non_windows_fails_before_download_or_load(self):
        with patch.object(r.platform,"system",return_value="Linux"), patch.object(r.native,"file_sha") as digest:
            with self.assertRaisesRegex(ValueError,"HOLD_PINNED_BUILD_HOST"):
                r.run_pilot("x","y","z")
            digest.assert_not_called()


if __name__=="__main__":
    unittest.main()

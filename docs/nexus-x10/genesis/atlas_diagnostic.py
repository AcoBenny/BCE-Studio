"""Read-only, bounded host/Job predicate witness around unchanged G12.1.
No return values, source files, gates, identities or resource limits are replaced.
Observer timings are diagnostic, not comparable performance evidence.
"""
import json
from pathlib import Path
import re
import sys
import atlas_real_probe as probe

MAX_ROWS = 32
DIGEST = re.compile(r"[0-9a-f]{64}")
FIELDS = ("active_processes", "job_limit_bytes", "private_bytes", "peak_job_commit_bytes")

def digest(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None

def cpu_predicates(host, work, raw_pair=(None, None)):
    a, b = host.get("cpu_hardware_sha256"), work.get("cpu_hardware_sha256")
    ca, cb = host.get("cpu", {}), work.get("cpu", {})
    return dict(model_digest_valid=digest(a), work_digest_valid=digest(b),
                digest_equal=digest(a) and digest(b) and a == b,
                host_id_valid=[digest(v) for v in raw_pair],
                host_id_equal=all(digest(v) for v in raw_pair) and raw_pair[0] == raw_pair[1],
                architecture_equal=ca.get("architecture") == cb.get("architecture"),
                cpu_model_present=[bool(ca.get("model")), bool(cb.get("model"))],
                model_equal=ca.get("model") == cb.get("model"),
                logical_cpu_equal=ca.get("logical_cpus") == cb.get("logical_cpus"),
                process_cpu_equal=ca.get("process_cpus") == cb.get("process_cpus"),
                os_equal=host.get("os") == work.get("os"),
                ram_total_equal=host.get("ram", {}).get("total_bytes") == work.get("ram", {}).get("total_bytes"),
                ram_total_present=[bool(x.get("ram", {}).get("total_bytes")) for x in (host, work)],
                volume_valid=[digest(x.get("volume_sha256")) for x in (host, work)])

def job_predicates(observed, cap):
    # Only numeric OS counters; do not export PID, model paths or secrets.
    v = {k: observed.get(k) if type(observed.get(k)) is int else None for k in FIELDS}
    return dict(cap_bytes=cap, **v, active_one=v["active_processes"] == 1,
                exact_cap=v["job_limit_bytes"] == cap,
                private_in_cap=type(v["private_bytes"]) is int and 0 < v["private_bytes"] <= cap,
                peak_in_cap=type(v["peak_job_commit_bytes"]) is int and 0 < v["peak_job_commit_bytes"] <= cap)

class Observer:
    def __init__(self, pilot):
        self.discovery = pilot.hd.discover.__code__
        self.cpu = pilot.cpu_identity.__code__
        self.job = pilot.remaining_fit.__code__
        self.sample = pilot.real.WinJob.sample.__code__
        self.last = []
        self.rows = []
        self.dropped = 0
        self.errors = 0
        self.sample_count = 0

    def add(self, event, data):
        if len(self.rows) < MAX_ROWS:
            self.rows.append(dict(event=event, **data))
        else:
            self.dropped += 1

    def __call__(self, frame, event, arg):
        code = frame.f_code
        if code not in (self.discovery, self.cpu, self.job, self.sample):
            return
        try:
            if code is self.discovery and event == "return" and type(arg) is dict:
                # Keep only last few actual objects, private raw digest never exported.
                raw = frame.f_locals.get("raw", {})
                self.last.append((arg, raw.get("host_sha256")))
                self.last = self.last[-4:]
            elif code is self.cpu and event == "call":
                a, b = (frame.f_locals[k] for k in ("host", "work_host"))
                raw_pair = tuple(next((s for h, s in self.last if h is x), None) for x in (a, b))
                self.add("ORIGINAL_CPU_IDENTITY_ENTRY", cpu_predicates(a, b, raw_pair))
            elif code is self.job and event == "call":
                local = frame.f_locals
                self.add("ORIGINAL_REMAINING_FIT_ENTRY", job_predicates(local["observed"], local["cap"]))
            elif code is self.sample and event == "return" and type(arg) is dict:
                self.sample_count += 1
                if self.sample_count <= 4:
                    self.add("OS_JOB_SAMPLE_RETURN", {k: arg.get(k) for k in FIELDS})
        except Exception:
            self.errors += 1  # observation failure does not alter original result

def main():
    if sys.getprofile() is not None:
        raise RuntimeError("HOLD_EXISTING_PROFILER")
    sys.path.insert(0, str(probe.ANN))
    import alpha_pilot
    if Path(alpha_pilot.__file__).resolve() != probe.ANN / "alpha_pilot.py":
        raise RuntimeError("HOLD_ORIGINAL_SOURCE_PATH")
    probe.verify_source()
    observer = Observer(alpha_pilot)
    try:
        sys.setprofile(observer)
        return probe.main()
    finally:
        sys.setprofile(None)
        print("G122_PREDICATES " + json.dumps(dict(rows=observer.rows, dropped=observer.dropped,
              observation_errors=observer.errors, job_samples_seen=observer.sample_count, evidence="ORIGINAL_PYTHON_GATE_ARGUMENTS",
              diagnostic_only=True), sort_keys=True), flush=True)

if __name__ == "__main__":
    raise SystemExit(main())

"""Read-only return observations for the verified owner. No product imports or probes."""
from contextlib import contextmanager
import sys
import threading

ORDER = ("ssd", "empty_lock", "completed_lock", "publication", "observation", "binding")
PHASES = {"writer", "stage_create", "stage_write", "stage_flush", "stage_inventory",
          "stage_security", "stage_identity", "stage_integrity", "handle_rename",
          "published_acl", "published_integrity", "complete"}
OUTCOMES = {"HOLD_NO_VERIFIED_SSD", "HOLD_OBSERVATION_SCOPE_CHANGED", "HOLD_OBSERVATION_LIMIT",
            "HOLD_OBSERVATION_EXPORT", "OBSERVATION_SAVED_NOT_PROMOTED"}
FAILURES = set(ORDER) | PHASES | (OUTCOMES - {"OBSERVATION_SAVED_NOT_PROMOTED"}) | {
    "medium", "cpu_identity", "volume_identity", "volume_match", "unexpected_sequence",
    "observer", "NONE"}


def bounded(data):
    if (type(data) is not dict or set(data) != {"checks","medium","cpu_identity","volume_identity",
                                               "native_match","first_failure"}
            or type(data["checks"]) is not list or data["checks"] != list(ORDER[:len(data["checks"])])
            or data["medium"] not in ("SSD","HDD","UNKNOWN","UNOBSERVED")
            or any(type(data[k]) is not bool for k in ("cpu_identity","volume_identity","native_match"))
            or data["first_failure"] not in FAILURES):
        raise ValueError("HOLD_REAL_RECEIPT")
    passed = (data["checks"] == list(ORDER) and data["first_failure"] == "NONE"
              and data["medium"] == "SSD" and data["cpu_identity"]
              and data["volume_identity"] and data["native_match"])
    return data, passed


class Witness:
    def __init__(self, policy):
        self.digest = policy.product.h.digest
        self.sites = {
            policy.require_ssd.__code__: "ssd",
            policy.Store.check_lock.__code__: "empty_lock",
            policy.Store.completed_lock.__code__: "completed_lock",
            policy.ReportPublisher.export_report.__code__: "publication",
            policy.product.Controller._observe.__code__: "observation",
            policy.Store.snapshot.__code__: "binding",
        }
        self.data = dict(checks=[], medium="UNOBSERVED", cpu_identity=False, volume_identity=False,
                         native_match=False, first_failure="NONE")

    def __call__(self, frame, event, result):
        if event != "return" or self.data["first_failure"] != "NONE":
            return
        try:
            site = self.sites.get(frame.f_code)
            if site:
                self.record(site, frame.f_locals, result)
        except Exception:
            self.data["first_failure"] = "observer"

    def record(self, site, local, result):
        d = self.data
        if site == "empty_lock" and local.get("size") != 0:
            return  # the two one-byte checks belong to completed_lock
        if site == "binding" and local.get("result") is None:
            return
        if site == "observation" and result in OUTCOMES and result != "OBSERVATION_SAVED_NOT_PROMOTED":
            d["first_failure"] = result
            return
        if len(d["checks"]) >= len(ORDER) or ORDER[len(d["checks"])] != site:
            d["first_failure"] = "unexpected_sequence"
            return
        error = site
        ok = result is not None
        if site == "ssd":
            host = local.get("host") or {}
            medium = host.get("storage", {}).get("medium")
            if medium in ("SSD","HDD","UNKNOWN"):
                d["medium"] = medium
            d["cpu_identity"] = self.digest(host.get("cpu_hardware_sha256"))
            volume = host.get("volume_sha256")
            d["volume_identity"] = self.digest(volume)
            # Original require_ssd returns only after native comparison to model parent.
            d["native_match"] = d["volume_identity"] and result == volume
            for key, value in (("medium",medium == "SSD"), ("cpu_identity",d["cpu_identity"]),
                               ("volume_identity",d["volume_identity"]), ("volume_match",d["native_match"])):
                if not value:
                    ok, error = False, key
                    break
        elif site == "publication":
            publisher = local["self"]
            ok = (ok and publisher.phase == "complete" and publisher.published and publisher.synced
                  and publisher.fd is None and result == publisher.target
                  and len(publisher.checks) == 9 and all(publisher.checks.values()))
            if publisher.phase in PHASES:
                error = publisher.phase
        elif site == "observation":
            ok = result == "OBSERVATION_SAVED_NOT_PROMOTED"
        if ok:
            d["checks"].append(site)
        else:
            d["first_failure"] = error


@contextmanager
def observe(policy):
    # Installed inside cleanup.watch. Keep its separate trace function untouched.
    if sys.getprofile() is not None or threading.getprofile() is not None:
        raise ValueError("HOLD_OBSERVER_CONFLICT")
    witness = Witness(policy)
    try:
        threading.setprofile(witness)
        sys.setprofile(witness)
        yield witness.data
    finally:
        sys.setprofile(None)
        threading.setprofile(None)

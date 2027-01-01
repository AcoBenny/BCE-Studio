"""Private, read-only archive contract. Inputs come from separately trusted custody."""
from dataclasses import dataclass
import hashlib
import json
import re

MANIFEST = "d906c95e101053057e434f90205adad44d617145b86c69970954553af4fc4743"
MAX_REPORTS = 32
MAX_REPORT = 256 * 1024
MAX_META = 16 * 1024
MAX_RECORDS = 34
GENESIS = bytes(32)
MEMORY = {"private_bytes", "working_set_bytes", "peak_working_set_bytes",
          "peak_process_commit_bytes", "peak_job_commit_bytes", "job_limit_bytes",
          "active_processes"}
HASHES = {"model_sha256", "map_sha256", "runtime_sha256", "strategy_sha256",
          "hardware_sha256", "volume_sha256"}


def need(condition):
    if not condition:
        raise ValueError("HOLD_ARCHIVE_CONTRACT")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def digest(value):
    return hashlib.sha256(canonical(value)).digest()


def pin(value):
    return type(value) is bytes and len(value)==32 and value!=GENESIS


@dataclass(frozen=True, repr=False)
class Generation:
    """Private external record, never reconstructed from a directory under review."""
    number: int
    previous: bytes
    owner: bytes
    store: bytes
    seal: bytes
    copy: bytes
    reports: int
    manifest: str

    def tip(self):
        return digest(["BCE-ARCHIVE-1", self.number, self.previous.hex(), self.owner.hex(),
                       self.store.hex(), self.seal.hex(), self.copy.hex(), self.reports, self.manifest])


def lineage(history, trusted_tip, current):
    """Check a proposed successor against an independently supplied committed tip."""
    need(type(history) is tuple and type(trusted_tip) is bytes and len(trusted_tip)==32)
    previous = GENESIS
    seen = set()
    for i, record in enumerate((*history,current),1):
        need(type(record) is Generation and type(record.number) is int and record.number==i)
        need(type(record.previous) is bytes and record.previous==previous and record.manifest==MANIFEST)
        need(type(record.reports) is int and 0<=record.reports<=MAX_REPORTS)
        need(pin(record.owner) and record.owner==current.owner)
        for key in (record.store,record.seal,record.copy):
            need(pin(key) and key not in seen)
            seen.add(key)
        if i<=len(history):
            need(record.reports==MAX_REPORTS)
            previous = record.tip()
    need(previous==trusted_tip)


def budgets(sizes, metadata, lock_size):
    need(type(lock_size) is int and lock_size in (0,1))
    need(len(sizes)<=MAX_REPORTS and (not sizes or lock_size==1))
    need(len(metadata)==1+lock_size+len(sizes)<=MAX_RECORDS)
    for group,bound,total in ((sizes,MAX_REPORT,8*1024**2),(metadata,MAX_META,MAX_RECORDS*MAX_META)):
        need(all(type(n) is int and 0<n<=bound for n in group) and sum(group)<=total)


def transition(index, old, current, final):
    """Validate the entire prefix, including the first-byte event, against the final files."""
    need(type(current) is dict and set(current)=={"lock","reports"} and type(current["reports"]) is dict)
    expected_lock = final["lock"][:2]+[int(index>0)]
    need(canonical(current["lock"])==canonical(expected_lock))
    reports = current["reports"]
    need(len(reports)==max(0,index-1) and old.keys()<=reports.keys()<=final["reports"].keys())
    for name,value in reports.items():
        need(canonical(value)==canonical(final["reports"][name]))
    return reports


def report(raw, volume, runtime):
    """Allow only the original CPU observation schema, including nested fields and raw format."""
    need(0<len(raw)<=MAX_REPORT)
    obj = json.loads(raw)
    need(type(obj) is dict and set(obj)=={"report","sha256"})
    # Original exporter formatting also excludes duplicate keys and hidden trailing payloads.
    need(raw==(json.dumps(obj,sort_keys=True,ensure_ascii=True,allow_nan=False,indent=2)+"\n").encode())
    row = obj["report"]
    need(type(row) is dict and obj["sha256"]==digest(row).hex())
    fixed = dict(schema="BCE-ANN-MEASURED-OBSERVATION-1",origin="MEASURED_NOT_EQUIVALENCE",
                 authority=False,policy_promotion=False,release="OWNED_JOB_EXIT",role="Rapid",
                 resource_scope="ENFORCED_OS_JOB_CAP_NOT_ENGINE_ALLOCATOR")
    need(set(row)==set(fixed)|HASHES|{"tokens","load_ms","wall_us","memory"})
    need(canonical({k:row[k] for k in fixed})==canonical(fixed))
    need(all(type(row[k]) is str and re.fullmatch("[a-f0-9]{64}",row[k]) for k in HASHES))
    need(row["runtime_sha256"]==runtime and row["volume_sha256"]==volume)
    tokens, memory = row["tokens"], row["memory"]
    need(type(tokens) is dict and set(tokens)=={"tokens_predicted","tokens_evaluated"})
    need(type(memory) is dict and set(memory)==MEMORY)
    need(all(type(n) is int and 0<=n<2**64 for n in
             (row["load_ms"],row["wall_us"],*tokens.values(),*memory.values())))
    need(row["wall_us"]>0 and 1<=tokens["tokens_predicted"]<=2048
         and tokens["tokens_evaluated"]>0 and sum(tokens.values())<=4096)
    need(memory["active_processes"]==1 and memory["job_limit_bytes"]>0)

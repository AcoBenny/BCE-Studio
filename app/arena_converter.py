"""Arena C17 and H1–H4 adapters; explicit experimental installed scope."""
from contextlib import contextmanager
import json
import math
import os
from pathlib import Path
import re
import sys
import stat

import install_core as core
import second_brain

APP = Path(__file__).resolve().parent
MODES = {"c17": "arena-c17-v1", "hybrid": "arena-hybrid-v1", "gguf": "arena-gguf-v1"}
COMMON = frozenset(("validate", "run"))
HYBRID = COMMON | {"activate", "registry", "rollback", "invalidate"}
GGUF = frozenset(("inspect", "confirm-rights", "revoke-rights", "convert", "resume", "recover"))
MODULES = frozenset("""adaptive_decoder brain_container brain_session c25_scope
conversion_contracts gguf_inspector hybrid_cost hybrid_engine legion llama_decoder
model_inventory model_plan neural_generation nli_operator operation_report
progressive_compiler registry_validation resource_plan studio_product studio_rights""".split())


INSTALLED_SCOPE = b"BCE-ARENA-INSTALLED-CONVERTER-1:EXPERIMENTAL_HOLD_REFERENCE\n"


def measured_resources(raw):
    """Project existing C20 observations, not a second sampler or RAM governor.

    Native counter names/units are retained so Windows transfer counters are
    never equated with Linux storage accounting. No paths, prompts, arbitrary
    strings or nonfinite measurements are admitted into the shareable result.
    The same projection is safe to apply again in Alpha diagnostics.
    """
    if type(raw) is not dict:
        return None
    counters = ("VmRSS","VmHWM","RssAnon","RssFile","read_bytes","write_bytes",
                "rchar","wchar","workingSet","peakWorkingSet","privateBytes",
                "readTransfer","writeTransfer","availPhys","totalPhys","loadPercent")
    def snapshot(value):
        if type(value) is not dict:
            return {}
        return {k:value[k] for k in counters if type(value.get(k)) is int
                and 0 <= value[k] <= (100 if k == "loadPercent" else 2**63-1)}
    result = {"process_before":snapshot(raw.get("process_before")),
              "process_after":snapshot(raw.get("process_after"))}
    for key in ("wall_seconds","cpu_seconds"):
        value=raw.get(key)
        if type(value) in (int,float) and 0 <= value <= 2**63-1 and math.isfinite(value):
            result[key]=value
    if not any(result.values()) and not any(k in result for k in ("wall_seconds","cpu_seconds")):
        return None
    result.update(scope="WHOLE_PROCESS_BEFORE_AFTER_NOT_OPERATION_PEAK",
                  io_scope="OS_PROCESS_COUNTERS_NOT_PHYSICAL_SSD",
                  counter_units="BYTES_EXCEPT_loadPercent_PERCENT",
                  timing_scope="MEASURED_C20_INNER_OPERATION")
    return result


def installed_scope():
    marker = APP / "converter-scope.txt"
    core.require(marker.is_file(), "explicit installed converter scope required")
    core.require(core.file_hash(marker) == (len(INSTALLED_SCOPE), core.digest(INSTALLED_SCOPE)),
                 "explicit installed converter scope required")


def application_tree():
    payload = APP.parent
    if (payload / "installer" / "install_core.py").is_file() and payload.name == "payload":
        version = payload.parent
        if version.parent.name == "versions":
            return core.safe_dir(version.parent.parent)
    return payload


def scope_label():
    return ("INSTALLED_EXPERIMENTAL_HOLD_REFERENCE" if
            (APP.parent / "installer" / "install_core.py").is_file()
            else "SOURCE_ONLY_HOLD_REFERENCE")


def verified_converter_root():
    if (APP.parent / "installer" / "install_core.py").is_file():
        installed_scope()
        root = core.safe_dir(APP / "BCE-FCR015")
    else:
        root = core.safe_dir(APP.parent / "research" / "bce-executable-memory" / "BCE-FCR015")
    pins_path = APP / "converter-pins.json"
    core.require(core.no_link(pins_path).st_size <= 16384, "converter pins cap")
    pins = json.loads(pins_path.read_bytes())
    core.require(type(pins) is dict and set(pins) == {m + ".py" for m in MODULES},
                 "converter pin inventory")
    for name, metadata in pins.items():
        size, digest = core.file_hash(root / name)
        core.require(metadata == {"size": size, "sha256": digest}, "converter source pin mismatch")
    # Refuse preloaded, shadowed modules rather than silently mixing implementations.
    core.require(not MODULES.intersection(sys.modules), "converter modules already loaded")
    return root


def header_preview(path):
    """Read-only C13 structural preview; invoke in a fresh process only."""
    root = verified_converter_root()
    path = Path(path)
    core.require(path.is_absolute() and ".." not in path.parts and path.suffix.lower() == ".gguf",
                 "Explicit absolute GGUF required")
    core.safe_dir(path.parent)
    core.no_link(path)
    sys.path.insert(0, str(root))
    import gguf_inspector as inspector
    import conversion_contracts as contracts
    core.require(all(Path(m.__file__).parent == root for m in (inspector, contracts)),
                 "converter import origin")
    report = inspector.inspect_model(path, full_hash=False)
    core.require(report["hash_status"] == "HEADER_ONLY" and report["sha256"] is None,
                 "header-only inspection required")
    adapter = contracts.capability(report["architecture"])
    return dict(hash_status="HEADER_ONLY", decoder_status="NOT_VALIDATED",
                architecture=report["architecture"] if adapter["adapter_id"] else "unknown",
                tensor_count=report["tensor_count"], file_bytes=report["file_bytes"],
                compatibility=report["compatibility"], adapter_availability=adapter["availability"])


def source_product():
    root = verified_converter_root()
    sys.path.insert(0, str(root))
    import studio_product as product
    import adaptive_decoder  # NumPy is required, never installed automatically.
    import operation_report
    core.require(Path(product.__file__).parent == root, "converter import origin")
    return product, operation_report.redact


def profile_name(value):
    core.require(type(value) is str and re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", value)
                 and value not in {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1,10)),
                                   *(f"lpt{i}" for i in range(1,10))}, "invalid profile name")
    return value


def exact(path, raw):
    core.require(core.no_link(path).st_size == len(raw) and path.read_bytes() == raw,
                 "unowned converter workspace/profile")


@contextmanager
def session(workspace, mode, name, create, budget, product, brain, expected):
    workspace = second_brain.external_directory(workspace)
    repo = application_tree()
    core.require(not workspace.is_relative_to(repo) and not repo.is_relative_to(workspace),
                 "workspace overlaps application/source tree")
    name = profile_name(name)
    core.require(type(create) is bool and type(budget) is int and 1 <= budget <= 128,
                 "profile policy")
    core.require(core.sha(expected), "trusted source SHA-256 required")
    brain = Path(brain)
    core.require(brain.is_absolute() and ".." not in brain.parts and brain.suffix.lower() == (".gguf" if mode == "gguf" else ".bcebrain"),
                 "explicit absolute input path required")
    second_brain.external_directory(brain.parent)
    core.no_link(brain)
    core.require(not brain.is_relative_to(workspace) and
                 (scope_label() == "SOURCE_ONLY_HOLD_REFERENCE" or not brain.is_relative_to(repo)),
                 "Brain must be outside managed workspace and application")
    root = workspace / MODES[mode]
    owner = ("BCE-ARENA-CONVERTER-1:" + mode + "\n").encode()
    if not os.path.lexists(root):
        core.require(create, "create profile explicitly first")
        root.mkdir()
        core.write_new(root / ".arena-owner", owner)
    root = core.safe_dir(root)
    exact(root / ".arena-owner", owner)
    with core.lease(root / ".arena-lease"):
        p = product.Profile(root, name)
        marker = p.path / ".arena-profile"
        if create:
            p.create(budget_mib=budget)  # Existing C20 policy, never overwrite.
            core.write_new(marker, owner)
        core.safe_dir(p.path)
        exact(marker, owner)
        allowed = {"config.json", ".arena-profile"}
        if mode == "hybrid":
            allowed |= {"c19-registry.sqlite", "c19-registry.sqlite.identity",
                        "c19-registry.sqlite-journal", "c19-registry.sqlite-wal",
                        "c19-registry.sqlite-shm"}
        for entry in p.path.iterdir():
            if mode == "gguf" and entry.name == "local-rights":
                # Existing rights authority validates grants, signature, permissions
                # and binding. We only refuse unexpected/linked entries up front.
                directory = core.safe_dir(entry)
                for i, member in enumerate(directory.iterdir()):
                    core.require(i < 1024 and (member.name in {"authority.key", "lock"} or
                                 re.fullmatch(r"[0-9a-f]{64}\.(?:grant|active|revoked)", member.name)),
                                 "unknown rights entry; preserve")
                    core.no_link(member)
            else:
                core.require(entry.name in allowed, "unknown profile entry; preserve")
                core.no_link(entry)
        config = p.config()
        core.require(create or budget == config["budget_mib"], "profile budget mismatch")
        yield p


class Adapter:
    def __init__(self, mode, product, profile, brain, expected, redact):
        self.mode, self.product, self.profile = mode, product, profile
        self.brain, self.expected, self.redact = Path(brain), expected, redact
        self.operations = HYBRID if mode == "hybrid" else COMMON
        # The existing profile, custody and admission code is authoritative.
        self.owner = second_brain.profile_owner(mode, profile)
        self.validation = self.product.load(profile, self.brain, expected)
        self.validation_config = self.product.key(profile.config())
        core.require(self.validation["status"] == "LOADED_EXPERIMENTAL", "Brain not admitted")

    def state(self):
        self.owner.check()
        return {"second_brain":second_brain.brain_receipt(self.owner,self.profile,self.product,self.validation,self.expected,self.validation_config),
                "mode": self.mode, "engine": "C17 CPU" if self.mode == "c17" else "C19 / H1–H4",
                "status": "LOADED_EXPERIMENTAL", "truth": None, "profile": self.profile.name,
                "brain_sha256": self.expected, "budget_mib": self.profile.config()["budget_mib"],
                "operations": sorted(self.operations), "scope": scope_label()}

    def call(self, operation, data):
        core.require(operation in self.operations and type(data) is dict, "operation excluded")
        self.owner.check()
        p, sp = self.profile, self.product
        if operation != "validate":
            core.require(sp.key(p.config()) == self.validation_config,
                         "profile changed since authenticated Brain load; verify again")
        # No client-supplied path, profile, route, budget, backend or generic CLI.
        if operation == "validate":
            core.require(not data, "invalid validation request")
            out = sp.load(p, self.brain, self.expected)
            self.validation = out
            self.validation_config = sp.key(p.config())
        elif operation == "run":
            core.require(set(data) == {"prompt", "limit", "persist"} and
                         type(data["prompt"]) is str and 0 < len(data["prompt"]) <= 4096 and
                         type(data["limit"]) is int and 1 <= data["limit"] <= 512 and
                         type(data["persist"]) is bool and (self.mode == "hybrid" or not data["persist"]),
                         "invalid generation request")
            out = sp.run(p, self.brain, self.expected, data["prompt"], data["limit"],
                         route="C17" if self.mode == "c17" else "C19", persist=data["persist"],
                         expected_profile=self.validation_config)
        elif operation == "activate":
            core.require(data == {"confirm": True} and data["confirm"] is True, "activation confirmation")
            out = sp.activate(p, self.brain, self.expected)
        elif operation == "registry":
            core.require(not data, "invalid registry request")
            import hybrid_engine as he
            import registry_validation as rv
            return second_brain.registry_view(self.owner,p,self.expected,he,rv)
        else:
            core.require(set(data) == {"revision", "confirm"} and data["confirm"] is True
                         and type(data["revision"]) is int and 1 <= data["revision"] <= 2**31-1,
                         "revision confirmation required")
            core.require(os.path.lexists(p.db), "activation required")
            import hybrid_engine as he
            import registry_validation as rv
            # Refuse a foreign/stale revision before opening the writer. Recheck
            # through the original authority below before executing the mutation.
            view=second_brain.registry_view(self.owner,p,self.expected,he,rv)
            core.require(any(r["id"]==data["revision"] and r["eligible"] for r in view["revisions"]), "revision outside selected Brain")
            with p.registry() as reg:
                # A selected Brain cannot roll back/invalidate another Brain or finite route.
                row = next((r for r in reg.status()["revisions"] if r["id"] == data["revision"]
                            and r["kind"] == "text" and r["source"] == self.expected
                            and r["valid"] == 1 and r["stamp"] == reg.stamp), None)
                core.require(row is not None, "revision outside selected Brain")
                out = (reg.rollback if operation == "rollback" else reg.invalidate)("text", data["revision"])
        # Expose only selected local result fields; no raw prompt, paths or private keys.
        result = {k: out[k] for k in ("status", "route", "observation_state", "provisional",
                  "persisted", "revision", "generation", "invalidated", "reason",
                  "revisions", "heads", "entries", "events") if k in out}
        result["truth"] = None
        if "result" in out:
            result["result"] = {k: out["result"][k] for k in ("status", "text", "stop_reason",
                               "selected_ids", "generated_ids") if k in out["result"]}
        if "receipt" in out:
            result["receipt"] = self.redact(out["receipt"])
        observed = measured_resources(out.get("product_resources"))
        if observed is not None:
            result["product_resources"] = observed
        if "hybrid_cost" in out:
            result["hybrid_cost"] = self.redact({"hybrid_cost": out["hybrid_cost"]}).get("hybrid_cost", {})
        return result


def selected_target(workspace, source, target):
    """Fixed local destination; never write into the repository or profile storage."""
    target = Path(target)
    source = Path(source)
    workspace = core.safe_dir(workspace)
    core.require(target.is_absolute() and ".." not in target.parts and
                 target.suffix.lower() == ".bcebrain", "explicit absolute .bcebrain destination")
    # Windows 8.3 path aliases can be ordinary, non-reparse directories.
    # C14 requires the canonical spelling. Check every lexical ancestor first,
    # then resolve and reverify the same directory identity. Do not follow links
    # or weaken C14's destination containment/alias checks.
    parent = second_brain.external_directory(target.parent)
    canonical = core.safe_dir(parent.resolve(strict=True))
    core.require(os.path.samestat(parent.lstat(), canonical.lstat()),
                 "destination parent identity changed")
    target = canonical / target.name
    source_parent = second_brain.external_directory(source.parent)
    source = core.safe_dir(source_parent.resolve(strict=True)) / source.name
    core.no_link(source)
    workspace = core.safe_dir(workspace.resolve(strict=True))
    for protected in (application_tree().resolve(strict=True), workspace):
        core.require(not target.is_relative_to(protected), "destination overlaps protected tree")
    core.require(target != source and not source.is_relative_to(Path(str(target)+".c14-work")),
                 "destination aliases input or contains input in staging")
    return target


def inspection_diagnostics(out):
    """Bounded, safe UI categories; never reflect tensor names or arbitrary metadata."""
    reasons = out.get("reasons")
    codes = set()
    prefixes = (("architecture:", "ARCHITECTURE_UNSUPPORTED"), ("shards:", "SHARDS_UNSUPPORTED"),
                ("type:", "TENSOR_TYPE_UNSUPPORTED"), ("tokenizer:", "TOKENIZER_UNSUPPORTED"),
                ("quantization version:", "QUANT_VERSION_UNSUPPORTED"),
                ("missing metadata:", "METADATA_MISSING"), ("unsupported metadata:", "METADATA_UNSUPPORTED"))
    if isinstance(reasons, list):
        for reason in reasons:
            code = next((code for prefix,code in prefixes if isinstance(reason,str) and reason.startswith(prefix)),
                        "DECODER_CONSTRAINT")
            codes.add(code)
    if out.get("decoder_status") == "UNSUPPORTED_FEATURE" and not codes:
        codes.add("DECODER_CONSTRAINT")
    preview = out.get("conversion_preview")
    result = {"reason_codes": sorted(codes)}
    if type(preview) is dict:
        item = {"eligible": preview.get("eligible") is True}
        for key in ("required_ram_bytes","available_ram_bytes"):
            value = preview.get(key)
            if type(value) is int and 0 <= value <= 2**63-1:
                item[key] = value
        result["ram_estimate"] = item
    return result


class ConversionAdapter:
    """Explicit GGUF inspection/rights/publication path using existing C20/C14."""
    operations = GGUF

    def __init__(self, product, profile, source, expected, target, redact):
        self.product, self.profile = product, profile
        self.source, self.expected, self.target = Path(source), expected, Path(target)
        self.redact = redact
        self.owner = second_brain.profile_owner("gguf",profile)
        self.inspected = None
        self.published = None

    def state(self):
        self.owner.check()
        config=self.product.key(self.profile.config())
        # Last validated publication, not a live file lease. The next explicit
        # Brain launch must authenticate the exact bytes again.
        handoff = (dict(self.published) if self.published is not None
                   and self.published["profile_digest"] == config else None)
        return {"second_brain":{"profile":self.owner.ref(config,"profile-config",config),
                                "source_sha256":self.expected,"status":"LAST_BOUND_INSPECTION" if self.inspected is not None and self.inspected["profile_digest"]==config else "INSPECTION_REQUIRED"},
                "mode": "gguf", "engine": "GGUF → Brain", "status": "INSPECTION_REQUIRED",
                "source_sha256": self.expected, "truth": None, "profile": self.profile.name,
                "handoff": handoff,
                "budget_mib": self.profile.config()["budget_mib"], "operations": sorted(self.operations),
                "scope": scope_label()}

    def projection(self, out):
        # The full receipt is private; only bounded selection and rights evidence is displayed.
        fields = ("status", "sha256", "source_bytes", "architecture", "tensor_count",
                  "decoder_status", "hash_status", "license_declared", "rights_status",
                  "rights_evidence_digest", "rights_evidence_url", "rights_summary",
                  "rights_scope", "rights_grant_id", "source_id", "inventory_id", "plan_id",
                  "bytes", "reused_bytes", "manifest_sha256")
        result = {k: out[k] for k in fields if k in out}
        result.update(inspection_diagnostics(out))
        # This descriptor comes from the pinned product, not GGUF metadata.
        if type(out.get("adapter_contract")) is dict:
            result["adapter_contract"] = out["adapter_contract"]
        if core.sha(out.get("adapter_binding")):
            result["adapter_binding"] = out["adapter_binding"]
        result["truth"] = None
        if "receipt" in out:
            result["receipt"] = self.redact(out["receipt"])
        observed = measured_resources(out.get("product_resources"))
        if observed is not None:
            result["product_resources"] = observed
        if "validation" in out:
            validation = out["validation"]
            result["validation"] = {k: validation[k] for k in ("status", "sha256", "source_sha256",
                                     "plan_id", "semantic", "neural") if k in validation}
        return result

    def record(self, out):
        self.inspected = None
        core.require(out.get("status") == "INSPECTED" and out.get("hash_status") == "FULL_SHA256"
                     and out.get("sha256") == self.expected, "trusted GGUF identity mismatch")
        profile_digest = self.product.key(self.profile.config())
        self.inspected = {"source_id": out.get("source_id"), "inventory_id": out.get("inventory_id"),
                          "plan_id": out.get("plan_id"), "profile_digest": profile_digest,
                          "rights_evidence_digest": out.get("rights_evidence_digest"),
                          "rights_grant_id": out.get("rights_grant_id"),
                          "decoder_status": out.get("decoder_status"),
                          "rights_status": out.get("rights_status")}
        result = self.projection(out)
        result["inspection"] = self.product.key(self.inspected)
        result["target_state"] = self.target_state()
        return result

    def target_state(self):
        if os.path.lexists(self.target):
            return "PUBLISHED_REVIEW_REQUIRED"
        if os.path.lexists(Path(str(self.target)+".c14-work")):
            return "CHECKPOINT_REVIEW_REQUIRED"
        return "NEW"

    def stage_preflight(self, operation):
        target = self.target
        core.safe_dir(target.parent)
        work = Path(str(target)+".c14-work")
        exists, staged = os.path.lexists(target), os.path.lexists(work)
        if operation == "convert":
            core.require(not exists and not staged, "new destination required; explicit resume/recover")
            return
        if operation == "resume":
            core.require(not exists and staged, "resume requires existing checkpoint and no target")
        else:
            core.require(exists, "published target required for recovery")
        if staged:
            core.safe_dir(work)
            entries = {p.name for p in work.iterdir()}
            core.require(entries <= {"data", "journal.json", "lock"}, "unknown stage entry; preserve")
            for name in entries - {"data"}:
                core.no_link(work/name)
            if operation == "resume":
                core.require({"data", "journal.json"} <= entries, "checkpoint incomplete; preserve")
                core.no_link(work/"data")
        if operation == "recover":
            info = target.lstat()
            core.require(stat.S_ISREG(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
                         "published target is not an ordinary file")
            if info.st_nlink != 1:
                core.require(info.st_nlink == 2 and staged and os.path.lexists(work/"data"),
                             "unowned target link; preserve")
                stage_info = (work/"data").lstat()
                core.require(stat.S_ISREG(stage_info.st_mode) and
                             not getattr(stage_info, "st_file_attributes", 0) & 0x400 and
                             stage_info.st_nlink == 2 and os.path.samestat(info, stage_info),
                             "unowned target link; preserve")
            elif staged and os.path.lexists(work/"data"):
                # Do not silently adopt a distinct orphan data file.
                raise ValueError("published target has unrelated staged data; manual review")

    def call(self, operation, data):
        core.require(operation in self.operations and type(data) is dict, "operation excluded")
        self.owner.check()
        p, sp = self.profile, self.product
        # A new operation invalidates the previous handoff; refused attempts
        # never publish a new receipt.
        self.published = None
        second_brain.external_directory(self.source.parent)
        second_brain.external_directory(self.target.parent)
        core.no_link(self.source)
        if operation == "inspect":
            core.require(not data, "invalid inspection request")
            self.inspected = None
            return self.record(sp.inspect(p, self.source))
        i = self.inspected
        core.require(i is not None and data.get("inspection") == sp.key(i) and
                     i["profile_digest"] == sp.key(p.config()), "fresh bound inspection required")
        if operation == "confirm-rights":
            core.require(set(data) == {"inspection", "evidence", "attestation"} and
                         i["decoder_status"] == "SCHEMA_PASS" and
                         core.sha(i["rights_evidence_digest"]) and
                         data["evidence"] == i["rights_evidence_digest"] and
                         data["attestation"] == sp.rights.ATTESTATION,
                         "reviewed evidence and local-only attestation required")
            return self.record(sp.confirm_rights(p, self.source, self.expected,
                data["evidence"], data["attestation"], expected_profile=i["profile_digest"],
                expected_plan=i["plan_id"], expected_inventory=i["inventory_id"]))
        if operation == "revoke-rights":
            core.require(set(data) == {"inspection", "confirm"} and data["confirm"] is True,
                         "revocation confirmation required")
            return self.record(sp.revoke_rights(p, self.source, self.expected,
                                               expected_profile=i["profile_digest"]))
        core.require(set(data) == {"inspection", "grant", "confirm"} and data["confirm"] is True and
                     i["rights_status"] == "LOCAL_RIGHTS_CONFIRMED" and core.sha(i["rights_grant_id"]) and
                     data["grant"] == i["rights_grant_id"], "active bound rights grant required")
        self.stage_preflight(operation)
        kw = {"expected_profile": i["profile_digest"], "expected_rights": i["rights_grant_id"]}
        # C20 re-verifies the trusted source, rights, plan, resources and target.
        # Fresh conversion cannot adopt an existing checkpoint. Recovery only
        # validates the published handle and never deletes/recopies its bytes.
        if operation == "recover":
            out = sp.recover(p, self.source, self.target, self.expected, **kw)
        else:
            out = sp.convert(p, self.source, self.target, self.expected,
                             resume_only=(operation == "resume"), **kw)
        v = out.get("validation", {})
        core.require(out.get("status") == ("RECOVERED_PUBLISHED" if operation == "recover" else "CONTAINER_PASS")
                     and core.sha(out.get("sha256")) and v.get("status") == "DECODER_SCHEMA_PASS"
                     and v.get("sha256") == out["sha256"]
                     and v.get("source_sha256") == self.expected and core.sha(i["plan_id"])
                     and v.get("plan_id") == i["plan_id"],
                     "published Brain validation mismatch")
        result = self.projection(out)
        result["brain_sha256"] = out["sha256"]
        result["target_state"] = self.target_state()
        self.published = {"brain_sha256": out["sha256"], "source_sha256": self.expected,
                          "plan_id": i["plan_id"], "profile_digest": i["profile_digest"]}
        return result

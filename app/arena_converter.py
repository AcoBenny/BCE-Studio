"""Source-only Arena C17 and H1–H4 adapters; no generic dispatch or fallback."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import sys

import install_core as core

APP = Path(__file__).resolve().parent
MODES = {"c17": "arena-c17-v1", "hybrid": "arena-hybrid-v1"}
COMMON = frozenset(("validate", "run"))
HYBRID = COMMON | {"activate", "registry", "rollback", "invalidate"}
MODULES = frozenset("""adaptive_decoder brain_container brain_session c25_scope
conversion_contracts gguf_inspector hybrid_cost hybrid_engine legion llama_decoder
model_inventory model_plan neural_generation nli_operator operation_report
progressive_compiler registry_validation resource_plan studio_product studio_rights""".split())


def source_product():
    # The installed C25 candidate excludes C19. Neither adapter is admitted to
    # installed Arena until independent package/scope admission; no implicit imports.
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
    workspace = core.safe_dir(workspace)
    repo = APP.parent
    core.require(not workspace.is_relative_to(repo) and not repo.is_relative_to(workspace),
                 "workspace overlaps application/source tree")
    name = profile_name(name)
    core.require(type(create) is bool and type(budget) is int and 1 <= budget <= 128,
                 "profile policy")
    core.require(core.sha(expected), "trusted Brain SHA-256 required")
    brain = Path(brain)
    core.require(brain.is_absolute() and ".." not in brain.parts and brain.suffix.lower() == ".bcebrain",
                 "explicit absolute .bcebrain path required")
    core.safe_dir(brain.parent)
    core.no_link(brain)
    core.require(not brain.is_relative_to(workspace), "Brain must be outside managed workspace")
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
        self.validation = self.product.load(profile, self.brain, expected)
        core.require(self.validation["status"] == "LOADED_EXPERIMENTAL", "Brain not admitted")

    def state(self):
        return {"mode": self.mode, "engine": "C17 CPU" if self.mode == "c17" else "C19 / H1–H4",
                "status": "LOADED_EXPERIMENTAL", "truth": None, "profile": self.profile.name,
                "brain_sha256": self.expected, "budget_mib": self.profile.config()["budget_mib"],
                "operations": sorted(self.operations), "scope": "SOURCE_ONLY_HOLD_REFERENCE"}

    def call(self, operation, data):
        core.require(operation in self.operations and type(data) is dict, "operation excluded")
        p, sp = self.profile, self.product
        # No client-supplied path, profile, route, budget, backend or generic CLI.
        if operation == "validate":
            core.require(not data, "invalid validation request")
            out = sp.load(p, self.brain, self.expected)
        elif operation == "run":
            core.require(set(data) == {"prompt", "limit", "persist"} and
                         type(data["prompt"]) is str and 0 < len(data["prompt"]) <= 4096 and
                         type(data["limit"]) is int and 1 <= data["limit"] <= 512 and
                         type(data["persist"]) is bool and (self.mode == "hybrid" or not data["persist"]),
                         "invalid generation request")
            out = sp.run(p, self.brain, self.expected, data["prompt"], data["limit"],
                         route="C17" if self.mode == "c17" else "C19", persist=data["persist"])
        elif operation == "activate":
            core.require(data == {"confirm": True} and data["confirm"] is True, "activation confirmation")
            out = sp.activate(p, self.brain, self.expected)
        elif operation == "registry":
            core.require(not data, "invalid registry request")
            if not os.path.lexists(p.db):
                return {"status": "ACTIVATION_REQUIRED", "truth": None, "revisions": [], "heads": [], "entries": []}
            with p.registry() as reg:
                out = reg.status()
        else:
            core.require(set(data) == {"revision", "confirm"} and data["confirm"] is True
                         and type(data["revision"]) is int and 1 <= data["revision"] <= 2**31-1,
                         "revision confirmation required")
            core.require(os.path.lexists(p.db), "activation required")
            with p.registry() as reg:
                # A selected Brain cannot roll back/invalidate another Brain or finite route.
                row = next((r for r in reg.status()["revisions"] if r["id"] == data["revision"]
                            and r["kind"] == "text" and r["source"] == self.expected), None)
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
        if "hybrid_cost" in out:
            result["hybrid_cost"] = self.redact({"hybrid_cost": out["hybrid_cost"]}).get("hybrid_cost", {})
        return result

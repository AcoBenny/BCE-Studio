"""Use the MB2 offline Ollama host with the explicit MB3 magnitude/unit schema."""

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from catalog import CATALOG
from normalizer import C, SCHEMA, normalize

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "BCL-MB2"))
import diagnose_qwen as mb2

ENGINE_SHA256 = "e705dd71898e18f2469b4b1479d35e385ab91e5fb2801660a71c2356633d6b10"


def diagnose(port, scratch, capabilities, result, exe):
    source = CATALOG["voltage-c0"]
    reviewed = source.record()
    result.update(source_sha256=reviewed["source_sha256"], contract_sha256=reviewed["contract_sha256"],
                  engine_sha256=ENGINE_SHA256)
    prompt = (C.SYSTEM.replace("keys kind,predicate,left,right,op,entity,value, all strings",
                               "keys kind,predicate,left,right,op,entity,value,unit, all strings")
              + ' Put only the exact ASCII numeric magnitude in value. Put the case-sensitive unit in unit. '
                'For example, "30 millivolts" has value "30" and unit "mV". Never write a unit in value.')
    payload = {"model": mb2.MODEL, "stream": False, "format": SCHEMA, "keep_alive": "2m",
               "options": {"num_predict": 256, "temperature": 0, "seed": 42, "num_gpu": 0},
               "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": source.text}]}
    if "thinking" in capabilities:
        payload["think"] = False
    result["think_false_requested"] = "think" in payload
    prior = None
    for limit in (256, 512):
        payload["options"]["num_predict"] = limit
        start = time.monotonic()
        attempt = {"num_predict": limit}
        result["attempts"].append(attempt)
        try:
            response = mb2.request(port, "/api/chat", payload, timeout=90)
        finally:
            attempt["elapsed_ms"] = round((time.monotonic() - start) * 1000, 3)
        (scratch / f"chat-{limit}.local.json").write_text(json.dumps(response, indent=2), encoding="utf-8")
        for field in ("done", "done_reason", "prompt_eval_count", "eval_count",
                      "load_duration", "prompt_eval_duration", "eval_duration", "total_duration"):
            attempt[field] = response.get(field)
        result["ps_after"] = [{"name": row.get("name"), "digest": row.get("digest"),
                               "size_vram": row.get("size_vram"), "size": row.get("size")}
                              for row in mb2.request(port, "/api/ps").get("models", [])]
        C.need(any(row["name"] == mb2.MODEL and row["digest"] == result["model_manifest_sha256"]
                   and row["size_vram"] == 0 for row in result["ps_after"]), "Expected local CPU weights")
        message = response.get("message", {})
        C.need(not message.get("tool_calls") and type(message.get("content")) is str,
               "Missing or unsupported proposal content")
        raw = message["content"].encode("utf-8")
        raw_hash = C.sha(raw)
        attempt["raw_sha256"] = raw_hash
        if limit == 256 and response.get("done_reason") == "length":
            prior = raw_hash
            continue
        C.need(response.get("done") is True and response.get("done_reason") == "stop" and raw_hash != prior,
               "Incomplete or repeated model proposal")
        normalized = normalize(raw, source.unit, expected_raw_sha=raw_hash)
        result["canonical_sha256"] = normalized["canonical_sha256"]
        C.need(normalized["proposal"] == source.proposal(),
               "Normalized proposal contradicts the independent source contract")
        (scratch / "approved-representation.local.json").write_bytes(raw)
        db = scratch / "oracle-fixture.db"
        backend = C.Backend(exe)
        backend.add(db, C.fact("edge", "anchor", "anchor"))
        prior_db = mb2.sha256(db)
        proof = C.exercise(backend, db, normalized["body"])
        C.need(mb2.sha256(db) == prior_db, "Verifier changed its source fixture")
        result.update(status="PASS_DIAGNOSTIC", independently_verified=proof["checks"],
                      proposal_sha256=raw_hash, source_fixture_unchanged=True, admitted_by_diagnostic=False)
        return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ollama", type=Path)
    parser.add_argument("cache", type=Path)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("--exe", type=Path, required=True)
    args = parser.parse_args()
    exe = args.exe.resolve()
    with exe.open("rb") as stream:
        C.need(hashlib.file_digest(stream, "sha256").hexdigest() == ENGINE_SHA256, "Qualified MB2 engine required")
    # Keep the verified weights, isolated service, attestation, and cleanup
    # from MB2. Replace only the schema, prompt and semantic verifier.
    mb2.run_probe = lambda port, scratch, capabilities, result: diagnose(
        port, scratch, capabilities, result, exe)
    sys.argv = [sys.argv[0], str(args.ollama), str(args.cache), str(args.scratch)]
    return mb2.main()


if __name__ == "__main__":
    sys.exit(main())

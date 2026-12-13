"""Evaluate one trusted synthetic proposal through an isolated local Ollama."""

import argparse
import ctypes
import hashlib
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "BCE-013"))
import compiler as C

MODEL = "qwen3:4b"
MODEL_REF = Path("manifests/registry.ollama.ai/library/qwen3/4b")
WEIGHTS_SHA256 = "3e4cb14174460404e7a233e531675303b2fbf7749c02f91864fe311ab6344e4f"
SOURCE = "voltage-c0"


def memory():
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
            (name, ctypes.c_uint64)
            for name in ("total", "available", "page", "page_available", "virtual",
                         "virtual_available", "extended_available")
        ]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError("Windows memory status unavailable")
    return {"physical_bytes": status.total, "available_bytes": status.available}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def stage_cache(source, target):
    manifest_path = source / MODEL_REF
    manifest = json.loads(manifest_path.read_bytes())
    model_layers = [row for row in manifest["layers"]
                    if row["mediaType"] == "application/vnd.ollama.image.model"]
    if len(model_layers) != 1 or model_layers[0]["digest"] != f"sha256:{WEIGHTS_SHA256}":
        raise ValueError("Existing cached model differs from the observed Qwen3 weights")
    (target / "blobs").mkdir(parents=True)
    (target / MODEL_REF).parent.mkdir(parents=True)
    for row in [manifest["config"], *manifest["layers"]]:
        algo, digest = row["digest"].split(":")
        if algo != "sha256" or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError("Invalid cached model manifest")
        blob = Path("blobs") / ("sha256-" + digest)
        shutil.copyfile(source / blob, target / blob)
        if (target / blob).stat().st_size != row["size"] or sha256(target / blob) != digest:
            raise ValueError("Cached model layer integrity mismatch")
    shutil.copyfile(manifest_path, target / MODEL_REF)
    return sha256(target / MODEL_REF)


def request(port, route, payload=None, timeout=3):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("POST" if payload is not None else "GET", route,
                           json.dumps(payload) if payload is not None else None,
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"{route} returned HTTP {response.status}")
        return json.loads(response.read(1024 * 1024))
    finally:
        connection.close()


def run_probe(port, scratch, capabilities, result):
    source = C.record(SOURCE)
    payload = {
        "model": MODEL, "stream": False, "format": C.SCHEMA, "keep_alive": "2m",
        "options": {"num_predict": 256, "temperature": 0, "seed": 42, "num_gpu": 0},
        "messages": [{"role": "system", "content": C.SYSTEM}, {"role": "user", "content": source["text"]}],
    }
    if "thinking" in capabilities:
        payload["think"] = False
    result["think_false_requested"] = "think" in payload
    result["source_sha256"] = source["source_sha256"]
    result["contract_sha256"] = source["contract_sha256"]
    attempts = result["attempts"]
    for limit in (256, 512):
        payload["options"]["num_predict"] = limit
        start = time.monotonic()
        attempt = {"num_predict": limit}
        attempts.append(attempt)
        try:
            reply = request(port, "/api/chat", payload, timeout=90)
        finally:
            attempt["elapsed_ms"] = round((time.monotonic() - start) * 1000, 3)
        (scratch / f"chat-{limit}.local.json").write_text(json.dumps(reply, indent=2), encoding="utf-8")
        for field in ("done", "done_reason", "prompt_eval_count", "eval_count",
                      "load_duration", "prompt_eval_duration", "eval_duration", "total_duration"):
            attempt[field] = reply.get(field)
        result["ps_after"] = [{"name": row.get("name"), "digest": row.get("digest"),
                               "size_vram": row.get("size_vram"), "size": row.get("size")}
                              for row in request(port, "/api/ps").get("models", [])]
        if not any(row["name"] == MODEL and row["digest"] == result["model_manifest_sha256"]
                   and row["size_vram"] == 0 for row in result["ps_after"]):
            raise ValueError("Running model digest or CPU-only scope differs")
        if limit == 256 and reply.get("done_reason") == "length":
            continue
        if reply.get("done") is not True or reply.get("done_reason") != "stop":
            raise ValueError("Incomplete model response")
        message = reply.get("message", {})
        if message.get("tool_calls") or type(message.get("content")) is not str:
            raise ValueError("Missing or unsupported proposal content")
        raw = message["content"].encode("utf-8")
        result["proposal_sha256"] = C.sha(raw)
        proposal = C.strict(raw)
        body = C.compile_proposal(proposal)
        if proposal != C.SOURCES[SOURCE]["proposal"]:
            raise ValueError("Proposal differs from the independently specified source contract")
        fixture = scratch / "oracle-fixture.db"
        backend = C.Backend()
        backend.add(fixture, C.fact("edge", "anchor", "anchor"))
        original = sha256(fixture)
        witness = C.exercise(backend, fixture, body)
        if sha256(fixture) != original:
            raise ValueError("Source fixture changed during verification")
        result.update(status="PASS_DIAGNOSTIC", independently_verified=witness["checks"],
                      source_fixture_unchanged=True)
        return


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ollama", type=Path)
    parser.add_argument("existing_model_cache", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    scratch = args.scratch.resolve()
    installed = Path.home() / "AppData" / "Local" / "BCEStudio"
    if os.name != "nt" or scratch.is_relative_to(installed.resolve()) or scratch.is_relative_to(HERE.parents[2]):
        parser.error("Use a new independent Windows experimental directory")
    scratch.mkdir(parents=True)
    result = {"model": MODEL, "weights_sha256": WEIGHTS_SHA256, "device": "CPU", "status": "HOLD",
              "public_scope": "one trusted synthetic BCE-013 source; no learning admission", "attempts": []}
    server = None
    try:
        result["memory_before"] = memory()
        models, profile, temporary = (scratch / name for name in ("models", "profile", "tmp"))
        profile.mkdir()
        temporary.mkdir()
        tempfile.tempdir = str(temporary)
        result["model_manifest_sha256"] = stage_cache(args.existing_model_cache.resolve(), models)
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith("OLLAMA_")}
        env.update(OLLAMA_NO_CLOUD="1", OLLAMA_HOST=f"127.0.0.1:{port}", OLLAMA_MODELS=str(models),
                   OLLAMA_NOPRUNE="1", OLLAMA_MAX_LOADED_MODELS="1", OLLAMA_CONTEXT_LENGTH="2048",
                   CUDA_VISIBLE_DEVICES="-1", ROCR_VISIBLE_DEVICES="-1", OLLAMA_VULKAN="0",
                   USERPROFILE=str(profile), TEMP=str(temporary), TMP=str(temporary))
        server_log = scratch / "server.local.log"
        with server_log.open("wb") as stream:
            server = subprocess.Popen([args.ollama.resolve(), "serve"], cwd=scratch, env=env,
                                      stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                                      creationflags=subprocess.CREATE_NO_WINDOW)
        deadline = time.monotonic() + 40
        while time.monotonic() < deadline and server.poll() is None:
            try:
                result["ollama_version"] = request(port, "/api/version")["version"]
                break
            except OSError:
                time.sleep(0.5)
        if "ollama_version" not in result or "cloud disabled: true" not in server_log.read_text(
            encoding="utf-8", errors="replace"
        ).lower():
            raise RuntimeError("The isolated server did not attest local-only mode")
        result["cloud_disabled"] = True
        tags = request(port, "/api/tags")["models"]
        if {(row["name"], row["digest"]) for row in tags} != {(MODEL, result["model_manifest_sha256"])}:
            raise ValueError("Isolated catalog or manifest digest differs")
        result["ps_before"] = request(port, "/api/ps")["models"]
        show = request(port, "/api/show", {"model": MODEL})
        capabilities = show.get("capabilities", [])
        if "completion" not in capabilities:
            raise ValueError("Existing model has no observed completion capability")
        result["capabilities"] = capabilities
        result["model_details"] = show.get("details", {})
        run_probe(port, scratch, capabilities, result)
    except (OSError, RuntimeError, ValueError, C.Rejected, KeyError) as err:
        result["reason"] = str(err)
    finally:
        if server is not None and server.poll() is None:
            try:
                server.terminate()
                server.wait(timeout=12)
            except (OSError, subprocess.SubprocessError) as err:
                result["cleanup_error"] = str(err)
        (scratch / "qwen-diagnostic.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": result["status"], "attempts": result["attempts"],
                          "reason": result.get("reason")}), flush=True)
    return 0 if result["status"] == "PASS_DIAGNOSTIC" else 2


if __name__ == "__main__":
    sys.exit(main())

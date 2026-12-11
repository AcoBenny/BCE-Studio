"""Reusable Windows checkout, evidence and local delivery primitives."""

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
from pathlib import Path


class Hold(RuntimeError):
    """A prerequisite or required observation is unavailable."""


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run_id():
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + os.urandom(4).hex()


class Delivery:
    def __init__(self, project, checkpoint, work, destination):
        if not re.fullmatch(r"[a-zA-Z0-9._-]+", project):
            raise ValueError("Invalid project name")
        if not re.fullmatch(r"[a-f0-9]{40}", checkpoint):
            raise ValueError("An exact Git commit is required")
        self.project = project
        self.checkpoint = checkpoint
        self.run_id = run_id()
        self.work = work.resolve() / self.run_id
        self.work.mkdir(parents=True)
        self.checkout = self.work / "source"
        self.destination = destination.resolve()
        self.records = []
        self.artifacts = []
        self.git = shutil.which("git")

    def command(self, name, args, *, cwd=None, env=None, timeout=180, allowed=(0,)):
        if not re.fullmatch(r"[a-z0-9-]+", name):
            raise ValueError("Invalid step name")
        print(f"Running {name}", flush=True)
        log = self.work / f"{len(self.records) + 1:02d}-{name}.log"
        start = time.monotonic()
        record = {"step": name, "status": "FAIL"}
        try:
            with log.open("wb") as stream:
                proc = subprocess.Popen(
                    [str(arg) for arg in args], cwd=cwd or self.work, env=env,
                    stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                )
                try:
                    code = proc.wait(timeout)
                except subprocess.TimeoutExpired:
                    subprocess.run(
                        [os.path.join(os.environ["SystemRoot"], "System32", "taskkill.exe"),
                         "/PID", str(proc.pid), "/T", "/F"],
                        stdout=stream, stderr=subprocess.STDOUT, timeout=20, check=False,
                    )
                    proc.kill()
                    proc.wait(10)
                    raise RuntimeError(f"{name} timed out") from None
            record["exit_code"] = code
            if code not in allowed:
                raise RuntimeError(f"{name} exited with code {code}")
            record["status"] = "PASS" if code == 0 else "HOLD"
            return log, code
        finally:
            record["seconds"] = round(time.monotonic() - start, 2)
            self.records.append(record)

    def record(self, name, status):
        self.records.append({"step": name, "status": status})

    def acquire(self, slug, branch, candidates, offline):
        if not self.git:
            raise Hold("Git unavailable")
        url = f"https://github.com/{slug}.git"
        accepted = {url.lower(), url.removesuffix(".git").lower(), f"git@github.com:{slug}.git".lower()}
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never",
                   GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_LFS_SKIP_SMUDGE="1")
        source = None
        ref = None
        for candidate in candidates:
            if not candidate or not candidate.is_dir():
                continue
            remote = subprocess.run(
                [self.git, "-C", str(candidate), "remote", "get-url", "origin"],
                env=env, capture_output=True, text=True, timeout=15, check=False,
            )
            if remote.returncode != 0 or remote.stdout.strip().lower() not in accepted:
                continue
            sources = subprocess.run(
                [self.git, "-C", str(candidate), "for-each-ref", "--contains", self.checkpoint,
                 "--format=%(refname)", f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"],
                env=env, capture_output=True, text=True, timeout=15, check=False,
            )
            if sources.returncode == 0 and sources.stdout.strip():
                source = candidate.resolve()
                ref = sources.stdout.splitlines()[0]
                break
        if not source and offline:
            raise Hold("Offline mode requires a local canonical checkout with the exact commit")
        git = [self.git, "-C", self.checkout, "-c", "core.autocrlf=false",
               "-c", "core.longpaths=true", "-c", "core.hooksPath=NUL"]
        if source:
            bundle = self.work / "source.bundle"
            self.command("git-local-snapshot", [self.git, "-C", source, "bundle", "create", bundle, ref], env=env)
            self.command("git-local-init", [self.git, "init", "--initial-branch=staging", self.checkout], env=env)
            self.command("git-local-import", [*git, "bundle", "unbundle", bundle], env=env)
            self.command("git-local-eol", [*git, "config", "--local", "core.autocrlf", "false"], env=env)
            self.command("git-local-paths", [*git, "config", "--local", "core.longpaths", "true"], env=env)
        else:
            self.command("git-clone", [self.git, "-c", "core.hooksPath=NUL", "clone",
                                      "--no-checkout", "--no-tags", "--config", "core.autocrlf=false",
                                      "--config", "core.longpaths=true", "--", url, self.checkout],
                         env=env, timeout=180)
            self.command("git-pilot-lineage", [*git, "merge-base", "--is-ancestor", self.checkpoint,
                                               f"refs/remotes/origin/{branch}"], env=env)
        self.command("git-checkout", [*git, "checkout", "--detach", self.checkpoint], env=env)
        log, _ = self.command("git-source-identity", [*git, "rev-parse", "HEAD"], env=env)
        if log.read_text(encoding="ascii").strip() != self.checkpoint:
            raise RuntimeError("Checkpoint mismatch")
        self.verify_tracked()

    def verify_tracked(self):
        self.command("git-tracked-files", [self.git, "-C", self.checkout, "diff", "--exit-code", "HEAD", "--"])

    def publish(self, files, byte_limit):
        if self.checkout in (self.destination, *self.destination.parents):
            raise ValueError("Choose a destination outside the source checkout")
        entries = []
        for path in files:
            details = path.lstat()
            if not stat.S_ISREG(details.st_mode) or details.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise RuntimeError("Unexpected delivery file type")
            entries.append({"file": path.name, "bytes": details.st_size, "sha256": sha256(path)})
        if sum(item["bytes"] for item in entries) > byte_limit or len({p.name.lower() for p in files}) != len(files):
            raise RuntimeError("Delivery size or name validation failed")
        self.destination.mkdir(parents=True, exist_ok=True)
        result = self.destination / f"{self.project}-{self.checkpoint[:8]}-{self.run_id}"
        with tempfile.TemporaryDirectory(prefix=f".{self.project}-", dir=self.destination) as staging:
            payload = Path(staging) / "delivery"
            payload.mkdir()
            for path, entry in zip(files, entries, strict=True):
                copy = payload / path.name
                shutil.copyfile(path, copy)
                if sha256(copy) != entry["sha256"]:
                    raise RuntimeError("Delivery copy digest mismatch")
            payload.rename(result)
        self.artifacts = entries
        self.record("local-delivery", "PASS")
        return result

    def report(self, status, checks):
        receipt = {"schema": 1, "project": self.project, "checkpoint": self.checkpoint,
                   "run_id": self.run_id, "status": status, "checks": checks,
                   "steps": self.records, "artifacts": self.artifacts}
        path = self.work / "result.public.json"
        path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        return path

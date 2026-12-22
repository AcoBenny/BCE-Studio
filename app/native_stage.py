"""Build-only materialization of Cargo output into a fresh unlinked candidate.
The source is an explicitly selected trusted build output, not a user workspace
or accepted runtime. Cargo may hardlink its release output. Copy its exact bytes
to a new private stage and apply unchanged product no-link and PE checks there.
No fallback, execution, packaging or approval.
"""
import argparse
import hashlib
import os
from pathlib import Path
import stat

from native_qualification import launch, require, trusted_exe

MAX_EXE = 64 * 1024 * 1024


def source_stat(st):
    require(stat.S_ISREG(st.st_mode) and not getattr(st, "st_file_attributes", 0) & 0x400
            and 0 < st.st_size <= MAX_EXE, "invalid build output type or size")
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_nlink)


def materialize(source, stage_dir, expected):
    require(launch.core.sha(expected), "independent build SHA-256 required")
    source = Path(source).absolute()
    stage_dir = Path(stage_dir).absolute()
    require(source.suffix.lower() == ".exe", "build output must be an EXE")
    launch.core.safe_dir(source.parent)
    launch.core.safe_dir(stage_dir.parent)
    first = source_stat(source.lstat())
    # Exclusive directory. Never use an existing stage or overwrite any file.
    stage_dir.mkdir()
    launch.core.safe_dir(stage_dir)
    target = stage_dir/"engine.exe"
    h = hashlib.sha256()
    size = 0
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    with os.fdopen(os.open(source, flags), "rb") as f, target.open("xb") as out:
        require(source_stat(os.fstat(f.fileno())) == first, "build output changed before copy")
        for chunk in iter(lambda: f.read(1024*1024), b""):
            size += len(chunk)
            require(size <= first[2], "build output grew")
            out.write(chunk)
            h.update(chunk)
        out.flush()
        os.fsync(out.fileno())
        require(source_stat(os.fstat(f.fileno())) == first, "build output changed during copy")
    require(source_stat(source.lstat()) == first, "build output path changed")
    require(size == first[2] and h.hexdigest() == expected, "copied build SHA mismatch")
    # Strict production gate still requires exactly one link and correct PE.
    require(launch.core.no_link(target).st_nlink == 1, "staged candidate not exclusive")
    trusted_exe(target, expected)
    return {"path": str(target), "bytes": size, "sha256": expected,
            "source_links": first[4], "staged_links": 1,
            "status": "STAGED_EXACT_BYTES_NOT_QUALIFIED"}


def main():
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--stage-dir", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(materialize(args.source, args.stage_dir, args.sha256), sort_keys=True))
    except (ValueError, OSError) as exc:
        parser.exit(2, "AR02 STAGE HOLD: " + str(exc) + "\n")


if __name__ == "__main__":
    main()

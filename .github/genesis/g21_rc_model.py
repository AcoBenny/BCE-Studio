"""Portable CPU experimental model constraints in addition to original HeldFile checks."""
import os
import stat
from pathlib import PureWindowsPath


def local_name(path):
    name = PureWindowsPath(path)
    if (not name.is_absolute() or len(name.drive) != 2 or name.suffix.casefold() != ".gguf"
            or any(":" in p or p.endswith((" ", ".")) for p in name.parts[1:])):
        raise ValueError("HOLD_MODEL_NAME")


def single_source(held):
    # Check path and live descriptor, then repeat HeldFile's native identity check.
    for s in (held.path.lstat(), os.fstat(held.stream.fileno())):
        if (not stat.S_ISREG(s.st_mode) or getattr(s, "st_file_attributes", 0) & 1024
                or s.st_nlink != 1 or not s.st_ino):
            raise ValueError("HOLD_MODEL_LINK")
    held.check()

"""Runner-only installed E2E; existing synthetic diagnostic, actual installed modules."""
import json
from pathlib import Path
import sys

def main(payload, workspace, scratch, report):
    payload, workspace, scratch, report = map(Path, (payload, workspace, scratch, report))
    sys.path.insert(0, str(payload / "app"))
    import start_center as center
    if center.APP != payload / "app" or Path(sys.executable) != payload / "runtime/python.exe":
        raise RuntimeError("installed runtime and module origin required")
    center.arena_converter.installed_scope()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import diagnostic
    if diagnostic.center is not center:
        raise RuntimeError("source fallback refused")
    diag = diagnostic.Diagnostic()
    try:
        diag.e2e(scratch, workspace=workspace)
        return 0
    finally:
        report.write_text(json.dumps({"checks": diag.checks, "sessions": diag.sessions,
                                     "operations": diag.operations, "failure": diag.failure},
                                    indent=2), encoding="utf-8")

if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))

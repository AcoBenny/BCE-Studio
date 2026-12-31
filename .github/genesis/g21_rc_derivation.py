"""Exact delta on a verified historical payload map. No in-place checkout edits."""
import ast
import json

import g21_portable_candidate as old

D = old.MODULES
COLD = D+"harness_endpoint.py"
RESOURCE = old.origin.GATEWAY
CTRL = D+"g21_portable_controller.py"
ENTRY = D+"g21_portable_service.py"
REMOVED = D+"portable_harness.py"
ADDED = D+"g21_rc_model.py"
CHANGED = {COLD,RESOURCE,CTRL,ENTRY,"README.md"}


def change(data, before, after):
    old.check(data.count(before) == 1)
    return data.replace(before,after)


def library(data):
    lines = data.splitlines(keepends=True)
    tree = ast.parse(data)
    main, = [f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name == "main"]
    dispatch = tree.body[-1]
    old.check(isinstance(dispatch, ast.If) and ast.unparse(dispatch.test) == "__name__ == '__main__'"
              and ast.unparse(dispatch.body[0]) == "raise SystemExit(main())")
    # Keep every other statement, including optional source pins after main.
    del lines[dispatch.lineno-1:dispatch.end_lineno]
    del lines[main.lineno-1:main.end_lineno]
    return b"".join(lines)


def derive(original, model_guard, source):
    files = dict(original)
    raw = files.pop("manifest.json")
    old.check(old.sha(raw) == old.MANIFEST)
    m = json.loads(raw)
    old.check(m["files"] == entries(files) and ADDED not in files)
    del files[REMOVED]
    files[ADDED] = model_guard
    files[COLD] = library(files[COLD])
    files[RESOURCE] = change(library(files[RESOURCE]),old.sha(original[COLD]).encode(),
                             old.sha(files[COLD]).encode())
    files[ENTRY] = change(files[ENTRY], b"    safe_chain(model)",
                          b"    from g21_rc_model import local_name\n    local_name(selected)\n    safe_chain(model)")
    data = change(files[CTRL], b"import shutil", b"import shutil\nfrom g21_rc_model import local_name, single_source")
    data = change(data, b'                safe_chain(path)',
                  b'                local_name(path)\n                safe_chain(path)')
    data = change(data, b'                    self.selection = source.initial',
                  b'                    single_source(source)\n                    self.selection = source.initial')
    data = change(data, b'            super().__init__(intent, plan, request, source, runtime)',
                  b'            single_source(source)\n            super().__init__(intent, plan, request, source, runtime)')
    files[CTRL] = change(data, b'            turn.before_process()',
                         b'            single_source(turn.fence.source)\n            turn.before_process()')
    files["README.md"] = change(files["README.md"],
        b"Legacy scripts are inert dependencies outside this contract.",
        b"RC preparation only. Legacy gateway CLIs removed. Do not run individual library modules.")
    old.check({k for k in files.keys() & m["files"].keys() if files[k] != original[k]} == CHANGED)
    for name in CHANGED | {ADDED}:
        if name.endswith(".py"):
            compile(files[name],name,"exec")
    m.update(files=entries(files),source=source)
    files["manifest.json"] = (json.dumps(m,sort_keys=True,indent=2)+"\n").encode()
    return files


def entries(files):
    return {k:dict(bytes=len(v),sha256=old.sha(v)) for k,v in files.items()}

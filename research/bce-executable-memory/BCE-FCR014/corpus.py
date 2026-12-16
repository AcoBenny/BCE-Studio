"""Extract a reproducible static import-clause inventory from installed CPython.
No source code execution or network; paths are relative to the stdlib root."""
import ast,hashlib,importlib.util,json,pathlib,platform,sys,sysconfig,tokenize
P=pathlib.Path
PACKAGES=('asyncio','collections','concurrent','email','http','importlib','json','logging','urllib','xml')
def candidates(root):
    # All available top-level pure-Python modules and package entrypoints,
    # and selected HTTP/email/data/concurrency package trees.
    paths=set()
    for name in sorted(sys.stdlib_module_names):
        for path in (root/(name+'.py'),root/name/'__init__.py'):
            if path.is_file():paths.add(path)
    for name in PACKAGES:
        paths.update(x for x in (root/name).rglob('*.py') if not any(z in ('test','tests','__pycache__') for z in x.relative_to(root).parts))
    return sorted(paths)
def get_module(path,root):
    parts=list(path.relative_to(root).with_suffix('').parts)
    if parts[-1]=='__init__':parts.pop()
    return '.'.join(parts)
def collect(root):
    rows=[]
    for path in candidates(root):
        raw=path.read_bytes()
        with tokenize.open(path) as f:tree=ast.parse(f.read(),filename=str(path.relative_to(root)))
        mod=get_module(path,root)
        pkg=mod if path.name=='__init__.py' else mod.rpartition('.')[0]
        imports={}
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):
                targets=[a.name for a in node.names]
            elif isinstance(node,ast.ImportFrom):
                if node.level:
                    try:targets=[importlib.util.resolve_name('.'*node.level+(node.module or ''),pkg)]
                    except ImportError:continue
                else:targets=[node.module] if node.module else []
            else:continue
            for target in targets:imports.setdefault(target,set()).add(node.lineno)
        rows.append(dict(module=mod,path=path.relative_to(root).as_posix(),sha256=hashlib.sha256(raw).hexdigest(),
                         imports={k:sorted(v) for k,v in sorted(imports.items())}))
    rows.sort(key=lambda r:r['module'])
    assert len({r['module'] for r in rows})==len(rows)
    return rows
def write(path,rows):
    with open(path,'w',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps(dict(schema='FCR014-static-import-clauses-1',python=platform.python_version(),
          implementation=platform.python_implementation(),platform=sys.platform,packages=PACKAGES),separators=(',',':'))+'\n')
        for row in rows:f.write(json.dumps(row,separators=(',',':'))+'\n')
def read(path):
    with open(path,encoding='utf-8') as f:
        header=json.loads(next(f));rows=[json.loads(line) for line in f]
    assert header['schema']=='FCR014-static-import-clauses-1'
    assert len({r['module'] for r in rows})==len(rows)
    return header,rows
if __name__=='__main__':
    root=P(sysconfig.get_path('stdlib'))
    rows=collect(root)
    write(sys.argv[1],rows)
    names={r['module'] for r in rows}
    print(json.dumps(dict(modules=len(rows),clauses=sum(len(r['imports']) for r in rows),
      occurrences=sum(len(v) for r in rows for v in r['imports'].values()),
      edges=sum(k in names for r in rows for k in r['imports']),bytes=P(sys.argv[1]).stat().st_size)))

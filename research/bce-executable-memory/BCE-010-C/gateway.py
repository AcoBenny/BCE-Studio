"""BCE-010 cooperative local-store gateway. No uncooperative writer guarantee.
Each admitted operation owns the sidecar transaction and rebuilds derived state.
No long-lived cache is shared across processes. A committed operation whose reply
was lost requires reconciliation by content ID; never retry a revoke blindly.
"""
from contextlib import contextmanager, closing
from pathlib import Path
import sqlite3, hashlib
from runtime import Runtime
from core import Hold, canon

class SafeRuntime(Runtime):
    """Close even if frozen Core.__init__ raises after sqlite3.connect."""
    def __init__(self,*args,**kwargs):
        try: super().__init__(*args,**kwargs)
        except BaseException:
            db=getattr(self,'db',None)
            if db is not None:db.close()
            raise

@contextmanager
def exclusive(path, timeout=2):
    p=Path(path).resolve()
    with closing(sqlite3.connect(str(p)+'.gate', timeout=timeout)) as gate:
        gate.execute('BEGIN IMMEDIATE')
        try: yield p
        finally: gate.rollback()

@contextmanager
def opened(path,schema,timeout=2):
    with exclusive(path,timeout) as p:
        # Do not silently create a replacement store during an ordinary operation.
        if not p.is_file(): raise Hold('store absent')
        with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as check:
            if check.execute('PRAGMA quick_check').fetchall()!=[('ok',)]: raise Hold('store integrity')
            tables={r[0] for r in check.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
            if not {'meta','cell','dep'}<=tables:raise Hold('store schema absent')
            if check.execute("SELECT v FROM meta WHERE k='schema'").fetchall()!=[(canon(schema),)]:raise Hold('store schema mismatch')
        engine=SafeRuntime(p,schema)
        try: yield engine
        finally: engine.close()

def operation(path,schema,action,args,timeout=2):
    if action not in ('fact','rule','revoke','query','inspect'): return {'status':'HOLD','reason':'action'}
    attempted=False
    try:
        with opened(path,schema,timeout) as e:
            if action=='query': return e.query(*args,learn=False)
            if action=='inspect': return {'status':'OK','value':e.inspect(*args)}
            attempted=True
            return {'status':'OK','value':getattr(e,action)(*args)}
    except (Hold,sqlite3.Error,ValueError,TypeError,KeyError,OSError) as exc:
        return {'status':'HOLD','reason':type(exc).__name__+': '+str(exc),'effect':'RECONCILE_REQUIRED' if attempted else 'NOT_STARTED'}

def verified_file(path,expected):
    """Closed immutable file + externally trusted digest only, not DB authentication."""
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()==expected

"""Test-only recovery of private crash fixtures, never an authoritative workspace."""
import json, os, sqlite3, stat, sys, time
from contextlib import closing
from pathlib import Path
CAP=8*1024**2
SUFFIXES=('-journal','-wal','-shm')

def need(ok,why):
    if not ok: raise ValueError(why)

def regular(p):
    s=p.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=CAP,'fixture file bounds/type')
    return s.st_size

def sidecars(p):
    out={}
    for suffix in SUFFIXES:
        q=Path(str(p)+suffix)
        if os.path.lexists(q): out[suffix]=regular(q)
    return out

def recover_copy(root,phase):
    # Only the test harness owns this isolated directory. No general recovery API.
    root=Path(root); need(root.is_dir() and not root.is_symlink(),'fixture directory')
    need(phase in ('precommit','postcommit'),'fixture phase')
    source=root/(phase+'.db'); target=root/(phase+'-recovered.db')
    regular(source); before=sidecars(source)
    need(set(before)<= {'-journal'},'unsupported sidecar')
    need(not os.path.lexists(target) and not sidecars(target),'destination exists')
    deadline=time.monotonic()+8
    def progress(): return int(time.monotonic()>=deadline)
    def backup_progress(status,remaining,total):
        need(status in (sqlite3.SQLITE_OK,sqlite3.SQLITE_DONE) and remaining>=0 and total>=0 and time.monotonic()<deadline,'backup blocked/bounded')
    def configure(c):
        c.execute('PRAGMA trusted_schema=OFF');c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA synchronous=FULL');c.set_progress_handler(progress,1000)
        need(c.execute('PRAGMA journal_mode').fetchone()==('delete',),'journal mode')
    def integrity(c):
        need(c.execute('PRAGMA integrity_check').fetchall()==[('ok',)],'integrity')
        need(c.execute('PRAGMA foreign_key_check').fetchone() is None,'foreign keys')
    # SQLite owns journal handling. Keep original crash fixture in quarantine;
    # construct a fresh SQLite backup rather than unlinking a residual journal.
    fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=rw',uri=True,timeout=0)) as src:
        configure(src);integrity(src)
        with closing(sqlite3.connect(target.resolve().as_uri()+'?mode=rw',uri=True,timeout=0)) as dst:
            configure(dst);src.backup(dst,pages=32,progress=backup_progress,sleep=0)
            integrity(dst)
    size=regular(target);need(not sidecars(target),'recovered copy not closed')
    return {'before':before,'after_source':sidecars(source),'after_target':{},'target_bytes':size,'integrity':'ok','foreign_keys':'ok','sqlite':sqlite3.sqlite_version}

def main():
    try:
        need(len(sys.argv)==3 and sys.stdin.buffer.read(1)==b'G','gate')
        need(json.loads(sys.stdin.buffer.readline(1024))=={'op':'recover_fixture'} and sys.stdin.buffer.read(1)==b'','request')
        result=recover_copy(sys.argv[1],sys.argv[2])
        print(json.dumps({'status':'OK','value':result}),flush=True)
    except (ValueError,OSError,sqlite3.Error):
        print(json.dumps({'status':'HOLD','reason':'fixture recovery refused'}),flush=True)
if __name__=='__main__':main()

"""Local SQLite mechanism experiment, NOT BCE Rust performance or Windows diagnosis."""
import hashlib,json,sqlite3,statistics,tempfile,time,platform
from pathlib import Path
from contextlib import closing

def trial(path,size):
    with closing(sqlite3.connect(path)) as c:
        c.execute('PRAGMA journal_mode=DELETE');c.execute('PRAGMA synchronous=FULL');c.execute('PRAGMA foreign_keys=ON')
        c.execute('CREATE TABLE cell(slot INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,body TEXT NOT NULL,active INTEGER CHECK(active IN(0,1)))');c.commit()
        rows=[(i+1,hashlib.sha256(b.encode()).hexdigest(),b,1) for i in range(1024) for b in [json.dumps({'kind':'fact','atom':['edge',f'n{i}','end']},sort_keys=True,separators=(',',':'))]]
        start=time.perf_counter()
        for i in range(0,len(rows),size):
            with c:
                c.execute('BEGIN IMMEDIATE');c.executemany('INSERT INTO cell(slot,id,body,active) VALUES(?,?,?,?)',rows[i:i+size])
        elapsed=(time.perf_counter()-start)*1000
        read=c.execute('SELECT slot,id,body,active FROM cell ORDER BY slot').fetchall();assert read==rows and c.execute('PRAGMA integrity_check').fetchone()==('ok',)
        return {'size':size,'transactions':len(rows)//size,'elapsed_ms':elapsed,'rows':len(read),'sha256':hashlib.sha256(json.dumps(read,separators=(',',':')).encode()).hexdigest(),'synchronous':c.execute('PRAGMA synchronous').fetchone()[0],'journal_mode':c.execute('PRAGMA journal_mode').fetchone()[0]}

def main():
    with tempfile.TemporaryDirectory() as td:
        out=[trial(Path(td)/f'{i}-{size}.db',size) for i in range(3) for size in ([1,32] if i%2==0 else [32,1])]
    assert len({x['sha256'] for x in out})==1
    med={str(size):statistics.median(x['elapsed_ms'] for x in out if x['size']==size) for size in (1,32)}
    print(json.dumps({'scope':'Local SQLite transaction microbenchmark only; no native Rust or Windows inference','host':platform.platform(),'sqlite':sqlite3.sqlite_version,'runs':out,'median_ms':med,'speedup':med['1']/med['32']},sort_keys=True))
if __name__=='__main__':main()

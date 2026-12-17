"""Non-destructive combined Studio profile backup: graph + typed C3 sidecar.
Per-store consistent snapshots; not a cross-database atomic live snapshot.
Restore publishes a new profile directory only, never replaces an existing one.
"""
import hashlib,json,os,sqlite3,tempfile,zipfile,shutil
from pathlib import Path
from types import SimpleNamespace
import adaptive_memory as a

LIMITS={'graph.zip':70*1024*1024,'cognitive-memory.db':320*1024*1024}
FORMAT='BCE-STUDIO-PROFILE-1'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def hashfile(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def c3_check(path):
    require(path.stat().st_size<=LIMITS['cognitive-memory.db'],'C3 snapshot cap')
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        require(db.execute('pragma quick_check').fetchall()==[('ok',)],'C3 integrity')
        require(db.execute('select format from c3_meta').fetchall()==[('C3-1',)],'C3 format')
        require(db.execute('select count(*) from c3_version').fetchone()[0]<=a.MAX_VERSIONS,'C3 history cap')
        for codec,body,digest,n,deps in db.execute('select codec,body,digest,n,deps from c3_version'):
            a.unpack(codec,body,digest,n)
            pins=json.loads(deps)
            require(type(pins) is list and len(pins)<=a.MAX_REFS,'C3 dependencies')
            for name,rev in pins:
                a.c.token(name);require(type(rev) is int and 0<=rev<2**31,'dependency revision')
                require(db.execute('select 1 from c3_version where name=? and rev=?',(name,rev)).fetchone() is not None,'missing dependency version')
        require(not db.execute('select 1 from c3_head h left join c3_version v on h.name=v.name and h.rev=v.rev where v.name is null limit 1').fetchone(),'missing active version')
        db.execute('select key from c3_warm limit 1').fetchall()
    finally:db.close()
def c3_snapshot(source,target):
    require(source.stat().st_size<=LIMITS['cognitive-memory.db'],'C3 source cap')
    src=sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True,timeout=5)
    dst=sqlite3.connect(target)
    try:
        src.backup(dst);dst.execute('delete from c3_warm');dst.commit()
    finally:dst.close();src.close()
    c3_check(target)
def export_profile(home,target,product):
    home=Path(home);target=Path(target).resolve()
    require(not target.exists() and target.parent.is_dir(),'backup target exists or parent missing')
    with tempfile.TemporaryDirectory(dir=target.parent,prefix='.bce-backup-') as tmp:
        tmp=Path(tmp);members={}
        if (home/'memory.db').is_file():
            product.run(SimpleNamespace(db=str(home/'memory.db'),mode='unified',budget=8192,op='export',archive=str(tmp/'graph.zip')))
            members['graph.zip']=tmp/'graph.zip'
        if (home/'cognitive-memory.db').is_file():
            c3_snapshot(home/'cognitive-memory.db',tmp/'cognitive-memory.db')
            members['cognitive-memory.db']=tmp/'cognitive-memory.db'
        require(bool(members),'profile empty')
        manifest={'format':FORMAT,'members':{}}
        for name,path in members.items():
            n=path.stat().st_size;require(n<=LIMITS[name],'snapshot cap')
            manifest['members'][name]={'bytes':n,'sha256':hashfile(path)}
        stage=tmp/'profile.zip'
        with zipfile.ZipFile(stage,'x',compression=zipfile.ZIP_STORED) as z:
            z.writestr('manifest.json',json.dumps(manifest))
            for name,path in members.items():z.write(path,name)
        with stage.open('r+b') as f:os.fsync(f.fileno())
        # Atomic no-clobber publication; fail closed on filesystems without hardlinks.
        os.link(stage,target)
        return manifest
def restore_profile(home,archive,product):
    home=Path(home).resolve();archive=Path(archive).resolve()
    require(not home.exists(),'restore requires absent profile; preserve existing profile first')
    require(archive.stat().st_size<=sum(LIMITS.values())+65536,'archive cap')
    home.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home.parent,prefix='.bce-restore-') as tmp:
        tmp=Path(tmp);stage=tmp/'profile';stage.mkdir()
        with zipfile.ZipFile(archive) as z:
            names=z.namelist()
            require(len(names)==len(set(names)) and 'manifest.json' in names and set(names)<=set(LIMITS)|{'manifest.json'},'archive members')
            require(z.getinfo('manifest.json').file_size<=4096,'manifest cap')
            manifest=json.loads(z.read('manifest.json'))
            require(type(manifest) is dict and manifest.get('format')==FORMAT and type(manifest.get('members')) is dict,'manifest format')
            members=manifest['members'];require(bool(members) and set(members)==set(names)-{'manifest.json'},'manifest members')
            for name,meta in members.items():
                n=meta['bytes'];require(type(n) is int and 0<=n<=LIMITS[name] and z.getinfo(name).file_size==n,'member cap')
                path=tmp/name;h=hashlib.sha256();count=0
                with z.open(name) as src,path.open('xb') as dst:
                    while True:
                        b=src.read(1024*1024)
                        if not b:break
                        count+=len(b);require(count<=n,'member overflow');dst.write(b);h.update(b)
                    dst.flush();os.fsync(dst.fileno())
                require(count==n and h.hexdigest()==meta['sha256'],'member digest')
        if 'graph.zip' in members:
            product.run(SimpleNamespace(db=str(stage/'memory.db'),mode='unified',budget=8192,op='restore',archive=str(tmp/'graph.zip')))
        if 'cognitive-memory.db' in members:
            source=tmp/'cognitive-memory.db';c3_check(source)
            c3_snapshot(source,stage/'cognitive-memory.db')
        require(not home.exists(),'profile appeared during restore')
        # Same-filesystem directory publication; nonempty destination cannot be replaced.
        os.rename(stage,home)
        return manifest

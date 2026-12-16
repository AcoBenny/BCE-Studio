import os,sys,subprocess,tempfile,zipfile,json,hashlib
from pathlib import Path
archive=Path('BCE-FCR015-Legion.zip')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
runs=[]
with tempfile.TemporaryDirectory(dir='.',prefix='Legion test ') as folder:
    root=Path(folder).resolve()
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(root)
    data=root/'BCE-FCR015';db=data/'memory.db';backup=data/'backup.zip'
    def run(label,expected='PASS'):
        r=subprocess.run([sys.executable,'-I','-B','legion.py'],cwd=root,env=dict(os.environ,LOCALAPPDATA=str(root)),capture_output=True,timeout=45)
        report=json.loads((data/'REPORT_SHARE.json').read_text())
        assert (r.returncode==0)==(expected=='PASS'),r.stderr
        assert report['status']==expected
        runs.append([label,report['status'],report['current'],r.returncode])
        return report
    first=run('first');h=sha(db)
    run('reopen');assert sha(db)==h
    db.unlink();run('missing');assert sha(db)==h
    db.write_bytes(b'broken');run('corrupt');assert sha(db)==h
    assert next(data.glob('quarantine-*/memory.db')).read_bytes()==b'broken'
    backup.write_bytes(b'broken');run('bad backup','FAIL');assert sha(db)==h
    db.write_bytes(b'also broken');run('both broken','FAIL');assert db.read_bytes()==b'also broken'
    (root/'BCE-FCR014/corpus.jsonl').write_bytes(b'changed')
    r=subprocess.run([sys.executable,'-I','-B','legion.py'],cwd=root,env=dict(os.environ,LOCALAPPDATA=str(root)),capture_output=True,timeout=45)
    assert r.returncode and b'checksum' in r.stderr
    runs.append(['tamper','refused'])
    print(json.dumps(dict(zip_sha256=sha(archive),cases=runs,first=first),indent=2))

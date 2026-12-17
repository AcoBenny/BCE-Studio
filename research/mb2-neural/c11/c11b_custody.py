"""One-shot custody of the C11B runner result; no rerun, no network."""
import hashlib, json, os, shutil, zipfile
from pathlib import Path
ROOT=Path.cwd()
E=ROOT/'research/mb2-neural/c11/c11b-evidence'
D=ROOT/'distributions/MB2-C11B'
raw=ROOT/'delivery'
pkg=raw/'BCE-MB2-C11-Windows-x64.zip'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
E.mkdir(exist_ok=False)
D.mkdir(exist_ok=False)
for p in (ROOT/'c11b-logs').glob('*'):
    if p.is_file():shutil.copyfile(p,E/p.name)
for p in ('receipt.json','SHA256.txt','build-dependencies.txt','package-evidence','tamper-evidence'):
    a=raw/p
    if a.is_file():shutil.copyfile(a,E/p)
    elif a.is_dir():shutil.copytree(a,E/p)
status='WINDOWS_PACKAGE_HOLD'
reason='no terminal packaging receipt'
receipt={}
if (raw/'receipt.json').is_file():
    try:
        receipt=json.loads((raw/'receipt.json').read_text())
        require(receipt['status']=='WINDOWS_PACKAGE_PASS','status')
        require(receipt['archive_sha256']=='ed993f4bc67aa3dd8131ac7c3e5f03296fc622da01dabe20703d4b215cb91d20','C9 custody')
        require(all(receipt[k]=='PASS' for k in ('native_dependencies','packaged_context','ui_callbacks','tamper')),'gates')
        require(pkg.stat().st_size==receipt['zip_bytes'] and sha(pkg)==receipt['zip_sha256'],'ZIP custody')
        require((raw/'SHA256.txt').read_text().split()[0]==receipt['zip_sha256'],'SHA file')
        # Preserve the exact qualified ZIP. GitHub blocks individual blobs >=100MiB.
        if pkg.stat().st_size<95*1024**2:
            shutil.copyfile(pkg,D/pkg.name)
        else:
            parts=[]
            with pkg.open('rb') as f:
                while data:=f.read(64*1024**2):
                    name=pkg.name+'.part%03d'%len(parts)
                    (D/name).write_bytes(data)
                    parts.append({'file':name,'sha256':sha(D/name),'bytes':len(data)})
            h=hashlib.sha256()
            for item in parts:
                with (D/item['file']).open('rb') as f:
                    for data in iter(lambda:f.read(1024**2),b''):h.update(data)
            require(h.hexdigest()==receipt['zip_sha256'],'split custody')
            (D/'PARTS.json').write_text(json.dumps(parts,indent=2))
        shutil.copyfile(raw/'SHA256.txt',D/'SHA256.txt')
        status='WINDOWS_PACKAGE_PASS'
        reason='qualified exact distribution archived'
    except Exception as exc:
        reason=str(exc)
        for p in D.iterdir():
            if p.is_file():p.unlink()
result=dict(status=status,reason=reason,source=os.environ['GITHUB_SHA'],
    run=int(os.environ['GITHUB_RUN_ID']),attempt=int(os.environ['GITHUB_RUN_ATTEMPT']),
    physical='NOT_RUN',semantic='HOLD_C9_UNCHANGED',receipt=receipt)
(E/'custody.json').write_text(json.dumps(result,indent=2))
(D/'README.md').write_text('# MB2-C11B Windows One-Click\n\n'+status+'\n\n'+reason+'\n\nIf PASS, verify SHA256.txt, extract the ZIP, run START.cmd. If split, concatenate PARTS.json files in listed order before verification. QUALIFY-LEGION.cmd performs physical measurements. No Stable promotion.\n')
(E/'manifest.json').write_text(json.dumps({p.relative_to(E).as_posix():sha(p) for p in E.rglob('*') if p.is_file()},indent=2))
with (ROOT/'docs/converter/CHECKPOINT.md').open('a',encoding='utf-8') as f:
    f.write('\n\n### 2026-12-17 | MB2-C11B single Windows package result / '+status+'\n')
    f.write(f"Source {result['source']}; run https://github.com/AcoBenny/BCE-Studio/actions/runs/{result['run']} attempt {result['attempt']}. {reason}. [Evidence](../../research/mb2-neural/c11/c11b-evidence/custody.json); [Distribution](../../distributions/MB2-C11B/README.md). C9/C10 qualification reused; no redundant historical suite or new teacher acquisition. Physical Lenovo and semantic truth HOLD; independent review and executable governance NOT_RUN. Public Windows standard runner, maximum 30min, expected compute 0 USD, invoice unverified. No retry or Stable.\n")
print(json.dumps(result,indent=2))

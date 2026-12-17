"""Owner-invoked single native Windows x64 freeze/package gate. No CI dispatch.
Requires a fresh CPython 3.12 x64 environment with requirements-build installed.
No network call, installation, model acquisition or repository push in this script.
"""
import hashlib, importlib.metadata, json, os, platform, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
ENGINE=HERE.parents[1]/'bce-executable-memory'/'BCE-FCR015'
sys.path.insert(0,str(ENGINE))
import contextual_product as cp
PROTECTED=REPO/'distributions'/'MB1-Final'
PINS={'numpy':cp.NUMPY,'pyinstaller':'6.16.0'}
NAME='BCE-MB2-C11-Windows-x64'
SIBLINGS=('BCE-FCR003','BCE-FCR004','BCE-FCR005','BCE-FCR006','BCE-FCR008','BCE-FCR012','BCE-FCR013','BCE-FCR014')

def require(ok,reason):
    if not ok:raise RuntimeError(reason)
def run(cmd,cwd,env=None,timeout=300):
    subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,check=True,timeout=timeout)
def manifest(root):
    return {p.relative_to(root).as_posix():cp.hashfile(p) for p in sorted(root.rglob('*')) if p.is_file()}
def build(out):
    require(os.name=='nt' and platform.machine().lower() in ('amd64','x86_64') and sys.maxsize>2**32,'Windows x64 native only')
    require(sys.version_info[:2]==(3,12),'CPython 3.12 build environment')
    for k,v in PINS.items():require(importlib.metadata.version(k)==v,k+' version')
    require(not out.exists(),'fresh output required')
    source=HERE.parent/'c9'/cp.NAME
    require(source.stat().st_size==cp.SIZE and cp.hashfile(source)==cp.SHA,'exact C9 archive')
    require(not out.resolve().is_relative_to(PROTECTED.resolve()),'MB1 distribution protected')
    out.mkdir(parents=True)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',
             HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
    with tempfile.TemporaryDirectory(prefix='bce-c11-build-') as tmp:
        work=Path(tmp);dist=work/'dist';spec=work/'spec';spec.mkdir()
        hidden=(PROTECTED/'freeze-imports.txt').read_text().splitlines()
        hidden += ['ctypes.wintypes','sqlite3','numpy','numpy._core._multiarray_umath','contextual_product',
                   'adaptive_contextual','contextual_operator','contextual_compiler','legion','profile_backup',
                   'adaptive_memory','carrier_spark','cognitive_ops','unified_converter','semantic_bridge',
                   'contrast_compiler','nli_operator','review_operator','open_review_operator','wordpiece_operator']
        args=[sys.executable,'-m','PyInstaller','--clean','--noconfirm','--onedir','--noupx','--name','BCE-Studio',
              '--distpath',dist,'--workpath',work/'build','--specpath',spec,'--paths',ENGINE,'--collect-all','encodings',
              '--collect-binaries','numpy']
        for d in SIBLINGS:args+=['--paths',ENGINE.parent/d]
        for m in sorted(set(hidden)):args+=['--hidden-import',m]
        run([*args,ENGINE/'studio.py'],work,env)
        root=dist/'BCE-Studio'
        run([sys.executable,ENGINE/'legion.py','--build'],work,env)
        with zipfile.ZipFile(work/'BCE-FCR015-Legion.zip') as z:
            require(z.testzip() is None,'FCR015 source pack')
            z.extractall(root)
        model=root/cp.MODEL_DIR;model.mkdir()
        shutil.copyfile(source,model/cp.NAME);shutil.copyfile(HERE/'qualification.json',model/'qualification.json')
        require(cp.verify_artifact(root)==model/cp.NAME,'model custody')
        (root/'START.cmd').write_text('@echo off\nsetlocal\ncd /d "%~dp0" || exit /b 1\nset OPENBLAS_NUM_THREADS=2\nset OMP_NUM_THREADS=2\nset MKL_NUM_THREADS=2\n"%~dp0BCE-Studio.exe"\nexit /b %errorlevel%\n',encoding='ascii')
        (root/'QUALIFY-LEGION.cmd').write_text('@echo off\nsetlocal\ncd /d "%~dp0" || exit /b 1\nset OPENBLAS_NUM_THREADS=2\nset OMP_NUM_THREADS=2\nset MKL_NUM_THREADS=2\n"%~dp0BCE-Studio.exe" --c11-qualify "%LOCALAPPDATA%\\BCE-Studio\\C11-reports"\nset "RC=%errorlevel%"\npause\nexit /b %RC%\n',encoding='ascii')
        shutil.copyfile(HERE/'OFFLINE-README.txt',root/'OFFLINE-README.txt')
        require(any(p.name.lower().endswith('.pyd') and 'multiarray' in p.name.lower() for p in root.rglob('*.pyd')),'NumPy native extension missing')
        require(any('openblas' in p.name.lower() and p.suffix.lower()=='.dll' for p in root.rglob('*.dll')),'NumPy BLAS DLL missing')
        (root/'studio-manifest.json').write_text(json.dumps(manifest(root),sort_keys=True),encoding='utf-8')
        pkg=Path(shutil.make_archive(str(out/NAME),'zip',root))
        test=work/'Extracted package with spaces';test.mkdir()
        with zipfile.ZipFile(pkg) as z:
            require(z.testzip() is None,'package ZIP CRC')
            z.extractall(test)
        # PATH does not include build Python; imported native modules must come from bundle.
        testenv=dict(env,PATH=os.environ['SystemRoot']+'\\System32')
        testenv.pop('PYTHONPATH',None);testenv.pop('PYTHONHOME',None)
        exe=test/'BCE-Studio.exe'
        run([exe,'--c11-package-smoke',out/'package-evidence'],test,testenv,timeout=420)
        run([exe,'--c11-ui-smoke'],test,testenv,timeout=100)
        t=test/cp.MODEL_DIR/cp.NAME
        with t.open('r+b') as f:
            a=f.read(1);f.seek(0);f.write(bytes([a[0]^1]))
        r=subprocess.run([str(exe),'--c11-package-smoke',str(out/'tamper-evidence')],cwd=test,env=testenv,capture_output=True,timeout=90)
        require(r.returncode!=0 and b'checksum mismatch' in r.stderr.lower(),'tamper refusal at startup')
        receipt=dict(status='WINDOWS_PACKAGE_PASS',archive_sha256=cp.SHA,zip_sha256=cp.hashfile(pkg),
                     zip_bytes=pkg.stat().st_size,exe_sha256=cp.hashfile(root/'BCE-Studio.exe'),
                     numpy=cp.NUMPY,pyinstaller=PINS['pyinstaller'],native_dependencies='PASS',
                     packaged_context='PASS',ui_callbacks='PASS',tamper='PASS',
                     git_blob_limit_ok=pkg.stat().st_size<100*1024**2,
                     physical='NOT_RUN',semantic_status='HOLD_C9_UNCHANGED')
        (out/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
        (out/'SHA256.txt').write_text(receipt['zip_sha256']+'  '+pkg.name+'\n',encoding='ascii')
        (out/'build-dependencies.txt').write_text('\n'.join(sorted(d.metadata['Name']+'=='+d.version for d in importlib.metadata.distributions())),encoding='utf-8')
        print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    require(len(sys.argv)==2,'usage: python build_windows.py NEW_OUTPUT_DIRECTORY')
    build(Path(sys.argv[1]).resolve())

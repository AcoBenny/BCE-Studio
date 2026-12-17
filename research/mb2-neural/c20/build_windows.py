"""One owner-invoked offline Windows x64 candidate build; no CI dispatch or download."""
import importlib.util, importlib.metadata, json, os, platform, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('c11_build_recipe',HERE.parent/'c11'/'build_windows.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
ENGINE=legacy.ENGINE;REPO=legacy.REPO
import contextual_product as cp
NAME='BCE-MB2-C20-Windows-x64-candidate'
FIXTURE_SHA='233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911'
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def cmd(root,name,s):
    (root/name).write_text(s,encoding='ascii')
def build(out):
    require(os.name=='nt' and platform.machine().lower() in ('amd64','x86_64') and sys.maxsize>2**32,'Windows x64 native only')
    require(sys.version_info[:2]==(3,12),'CPython 3.12 x64 required')
    for k,v in legacy.PINS.items():require(importlib.metadata.version(k)==v,k+' version')
    require(not os.path.lexists(out),'fresh output directory required')
    require(not out.resolve().is_relative_to((REPO/'distributions').resolve()),'existing distributions protected')
    archive=HERE.parent/'c9'/cp.NAME;fixture=HERE.parent/'c15'/'tiny-mixed.bcebrain'
    require(archive.stat().st_size==cp.SIZE and cp.hashfile(archive)==cp.SHA,'exact C9 archive required; no download')
    require(cp.hashfile(fixture)==FIXTURE_SHA,'C15 fixture custody')
    out.mkdir(parents=True)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1')
    with tempfile.TemporaryDirectory(prefix='bce-c20-build-') as tmp:
        work=Path(tmp);dist=work/'dist';spec=work/'spec';spec.mkdir()
        hidden=(legacy.PROTECTED/'freeze-imports.txt').read_text().splitlines()
        hidden += ['ctypes.wintypes','sqlite3','numpy','numpy._core._multiarray_umath','contextual_product','adaptive_contextual','contextual_operator','contextual_compiler','legion','profile_backup','adaptive_memory','carrier_spark','cognitive_ops','unified_converter','semantic_bridge','contrast_compiler','nli_operator','review_operator','open_review_operator','wordpiece_operator','gguf_inspector','brain_container','llama_decoder','neural_generation','adaptive_decoder','progressive_compiler','hybrid_engine','studio_product']
        args=[sys.executable,'-m','PyInstaller','--clean','--noconfirm','--onedir','--noupx','--name','BCE-Studio','--distpath',dist,'--workpath',work/'build','--specpath',spec,'--paths',ENGINE,'--collect-all','encodings','--collect-binaries','numpy']
        for d in legacy.SIBLINGS:args+=['--paths',ENGINE.parent/d]
        for m in sorted(set(hidden)):args+=['--hidden-import',m]
        legacy.run([*args,ENGINE/'studio.py'],work,env)
        root=dist/'BCE-Studio'
        legacy.run([sys.executable,ENGINE/'legion.py','--build'],work,env)
        with zipfile.ZipFile(work/'BCE-FCR015-Legion.zip') as z:
            require(z.testzip() is None,'FCR015 source pack');z.extractall(root)
        model=root/cp.MODEL_DIR;model.mkdir()
        shutil.copyfile(archive,model/cp.NAME);shutil.copyfile(HERE.parent/'c11'/'qualification.json',model/'qualification.json')
        require(cp.verify_artifact(root)==model/cp.NAME,'C9 custody')
        (root/'c20-fixture').mkdir();shutil.copyfile(fixture,root/'c20-fixture'/'tiny-mixed.bcebrain')
        start='@echo off\nsetlocal\ncd /d "%~dp0" || exit /b 1\nset OPENBLAS_NUM_THREADS=2\nset OMP_NUM_THREADS=2\nset MKL_NUM_THREADS=2\n'
        cmd(root,'START.cmd',start+'"%~dp0BCE-Studio.exe"\nexit /b %errorlevel%\n')
        cmd(root,'QUALIFY-LEGION.cmd',start+'"%~dp0BCE-Studio.exe" --c20-qualify "%LOCALAPPDATA%\\BCE-Studio\\C20-reports"\nset "RC=%errorlevel%"\npause\nexit /b %RC%\n')
        shutil.copyfile(HERE/'OFFLINE-README.txt',root/'OFFLINE-README.txt')
        require(any('multiarray' in p.name.lower() for p in root.rglob('*.pyd')),'NumPy native extension')
        require(any('openblas' in p.name.lower() for p in root.rglob('*.dll')),'NumPy BLAS DLL')
        require(any(p.name.lower().startswith('vcruntime140') for p in root.rglob('*.dll')),'VCRuntime DLL')
        (root/'studio-manifest.json').write_text(json.dumps(legacy.manifest(root),sort_keys=True),encoding='utf-8')
        package=Path(shutil.make_archive(str(out/NAME),'zip',root))
        test=work/'Extracted package with spaces';test.mkdir()
        with zipfile.ZipFile(package) as z:
            require(z.testzip() is None,'ZIP CRC');z.extractall(test)
        testenv=dict(env,PATH=os.environ['SystemRoot']+'\\System32');testenv.pop('PYTHONPATH',None);testenv.pop('PYTHONHOME',None)
        exe=test/'BCE-Studio.exe'
        # Changed package and Studio callbacks only: no old exhaustive replay.
        legacy.run([exe,'--c20-smoke',out/'c20-lifecycle.json'],test,testenv,timeout=420)
        legacy.run([exe,'--c20-ui-smoke'],test,testenv,timeout=120)
        legacy.run([exe,'--c11-package-smoke',out/'c11-affected'],test,testenv,timeout=420)
        legacy.run([exe,'--c11-ui-smoke'],test,testenv,timeout=120)
        for t in (test/'c20-fixture'/'tiny-mixed.bcebrain',test/cp.MODEL_DIR/cp.NAME):
            with t.open('r+b') as f:a=f.read(1);f.seek(0);f.write(bytes([a[0]^1]))
            r=subprocess.run([str(exe),'--c20-smoke',str(out/'must-not-exist.json')],cwd=test,env=testenv,capture_output=True,timeout=90)
            require(r.returncode!=0 and b'checksum mismatch' in r.stderr.lower(),'packaged tamper refusal')
            with t.open('r+b') as f:f.write(a)
        receipt=dict(status='WINDOWS_PACKAGE_SYNTHETIC_PASS',zip_sha256=cp.hashfile(package),zip_bytes=package.stat().st_size,exe_sha256=cp.hashfile(root/'BCE-Studio.exe'),numpy=cp.NUMPY,pyinstaller=legacy.PINS['pyinstaller'],native_deps='PASS',c20_lifecycle='PASS',c20_gui='PASS',c11_affected='PASS',tamper='PASS',hybrid_frozen='HOLD',physical='NOT_RUN',real_model='HOLD',git_blob_limit_ok=package.stat().st_size<100*1024**2)
        (out/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
        (out/'SHA256.txt').write_text(receipt['zip_sha256']+'  '+package.name+'\n',encoding='ascii')
        (out/'build-dependencies.txt').write_text('\n'.join(sorted(d.metadata['Name']+'=='+d.version for d in importlib.metadata.distributions())),encoding='utf-8')
        print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    require(len(sys.argv)==2,'usage: python build_windows.py NEW_OUTPUT_DIRECTORY')
    build(Path(sys.argv[1]).resolve())

"""Build the G16.9R model-free Windows x64 bundle from exact existing custody."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import sys
import zipfile

import resource_harness_endpoint as gateway
import product_runtime as engine
import portable_manifest as pm

ROOT=gateway.cold.ROOT
HERE=Path(__file__).absolute().parent
NAME='BCE-Genesis-G16.9R-Windows-x64.zip'
EXTRA={
 'docs/ann/local_registration.py':'c393ee7387ee0bb6c1c83e9d2eb44638eb6be7cf83db5d79cc34d392c8f40507',
 'docs/ann/provider_observer.py':'292bb055e31deac71d990d91196a9e1fe1ddac6a69710d18aa8678609484e64e',
}
LAUNCHERS={
 'Start_BCE_Genesis_Harness.cmd':'',
 'Stop_BCE_Genesis_Harness.cmd':'--stop ',
 'Probe_BCE_Genesis_Harness.cmd':'--probe ',
}
README="""# BCE Genesis G16.9R — experimental Windows x64 portable
Extract all files to a new local directory. Verify the SHA256 of the entire ZIP against
the published receipt before extraction. No installed Python, GPU, model conversion,
model downloads or internet needed at launch. Included: private CPython 3.12 x64
standard library and pinned llama.cpp b13667 CPU archive with license notices.

Double-click Start_BCE_Genesis_Harness.cmd. Enter absolute paths of existing GGUF
models for Rapid/Mediu/Complex (Enter skips each role). No model is included,
auto-selected from disk or loaded at startup. No persistent model settings: the
caller selects paths each launch. Headless explicit example:
  Start_BCE_Genesis_Harness.cmd --headless --rapid "C:\\Models\\existing.gguf"
The console reports the loopback /v1 base URL and private session.json path.
Use the API key inside session.json as the harness bearer. Keep it private.
The separately ACL-protected owner.json contains only the owner shutdown credential;
do NOT pass it to the agent. To inspect the actual bounded protocol use:
  Probe_BCE_Genesis_Harness.cmd "<absolute session.json path>"
To close safely press Ctrl+C in the launcher console or run:
  Stop_BCE_Genesis_Harness.cmd "<absolute owner.json path>"
STOP_REQUESTED is not release confirmation; wait for BCE_HARNESS_EXIT and process exit.
Unknown release or nonempty owned workspace remains HOLD; no global process termination
or recursive cleanup of user data. The package is read-only at runtime, credentials
and fresh workspace are outside it under the current user's LOCALAPPDATA.
The headless --state-parent option requires an existing absolute local directory.

This is the unchanged G16.8R cold CPU resource gateway. Explicit Rapid/Mediu/Complex
or model=auto with bce_workload_class=simple/medium/complex. Explicit context_tokens
256/512/1024/2048/4096; auto context_tokens=0 requires bce_prompt_tokens_max. Default
one thread. Temperature 0, seed 1, n 1, bounded text history, actual native tokenizer
enforces the declared ceiling. Unknown features, GPU, tools, warm and missing roles HOLD;
no fallback. GET /v1/models lists configured, not admitted, models. GET
/v1/bce/capabilities lists the exact contract; /v1/bce/plan requires request ID.
SSE and request-ID cancellation use the unchanged original endpoint. No actual Hermes
or other named harness inference/compatibility claim. Native --native-check is an
optional standalone real model-free capability observation, not an inference test.

The portable artifact is experimental, not signed or Stable. The internal manifest
detects file corruption/extra entries relative to the manifest; an attacker who can
rewrite bootstrap/Python/manifest is outside this integrity boundary. Verify the
published ZIP digest from GitHub first. No lowest-resource physical fit or speedup
claim. Personal laptop excluded from intermediate testing; Windows Actions only.
"""

def copy_inputs(dest):
    gateway.verify_sources()
    paths=set(gateway.cold.PINS)|set(EXTRA)|{'docs/nexus-x10/genesis/'+x+'.py' for x in gateway.EXTRA_PINS}
    paths.update('docs/nexus-x10/genesis/'+x+'.py' for x in ('resource_harness_endpoint','portable_harness','portable_service','portable_manifest','portable_acl'))
    for path in sorted(paths):
        source=ROOT/path;pm.safe_chain(source);target=dest/path
        if path in EXTRA:pm.need(pm.sha(source)==EXTRA[path],'HOLD_EXTRA_SOURCE_REVISION')
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    return len(paths)

def pe_x64(path):
    with path.open('rb') as f:
        pm.need(f.read(2)==b'MZ','HOLD_PYTHON_PE')
        f.seek(60);offset=struct.unpack('<I',f.read(4))[0];f.seek(offset)
        pm.need(f.read(6)==b'PE\x00\x00\x64\x86','HOLD_PYTHON_PE_X64')

def copy_python(dest):
    pm.need(os.name=='nt' and platform.machine().lower() in ('amd64','x86_64') and struct.calcsize('P')==8
            and sys.version_info[:2]==(3,12),'HOLD_WINDOWS_PYTHON_312_X64')
    base=Path(sys.base_prefix);pm.safe_chain(base);target=dest/'runtime';target.mkdir()
    for p in base.iterdir():
        # Only the actual python.exe is used. Hosted installations may expose
        # alternate .exe aliases as reparse points; deliberately omit all of them.
        if p.suffix.lower()=='.exe' and p.name.lower()!='python.exe':
            if getattr(p.lstat(),'st_file_attributes',0)&1024:
                print('G169R_EXCLUDED_UNUSED_PYTHON_ALIAS '+p.name,flush=True)
            continue
        if p.is_file() and (p.name.lower()=='python.exe' or p.suffix.lower() in ('.dll','.pyd') or p.name.lower().startswith(('license','notice'))):
            try:pm.safe_chain(p)
            except ValueError:
                print('G169R_REQUIRED_PYTHON_MEMBER_HOLD '+p.name,flush=True);raise
            shutil.copyfile(p,target/p.name)
    for name in ('Lib','DLLs'):
        pm.safe_chain(base/name)
        shutil.copytree(base/name,target/name,symlinks=True,ignore=shutil.ignore_patterns('__pycache__','site-packages','test','tests','*.pyc','ensurepip'))
    pm.need((target/'LICENSE.txt').is_file() and (target/'python312.dll').is_file(),'HOLD_PYTHON_LICENSE')
    pe_x64(target/'python.exe')

def launchers(dest):
    for name,mode in LAUNCHERS.items():
        cmd=('@echo off\r\nsetlocal\r\n'
             '"%~dp0runtime\\python.exe" -I -B -S "%~dp0docs\\nexus-x10\\genesis\\portable_harness.py" '+mode+'%*\r\n'
             'set "BCE_EXIT=%ERRORLEVEL%"\r\n'
             'if not "%BCE_EXIT%"=="0" if "%~1"=="" pause\r\nexit /b %BCE_EXIT%\r\n')
        (dest/name).write_bytes(cmd.encode('ascii'))

def build(out,source):
    out=Path(out);pm.safe_chain(out);out.mkdir(exist_ok=False)
    stage=out/'stage';stage.mkdir()
    count=copy_inputs(stage);copy_python(stage);launchers(stage)
    (stage/'README.md').write_text(README,encoding='utf-8')
    assets=ROOT/'docs/ann/runtime-assets'
    archive=out/gateway.backend.CPU_ASSET
    engine.assemble_custody(assets,archive)
    engine.stage_engine(archive,assets/'LICENSE-llama.cpp.txt',stage/'engine')
    archive.unlink()
    m=pm.write(stage,source,platform.python_version(),gateway.backend.ARCHIVE)
    target=out/NAME
    with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(m['files']|{'manifest.json':None}):z.write(stage/path,path)
    # Verify extraction of exact package only, never extract untrusted external input.
    extracted=out/'extracted';extracted.mkdir()
    with zipfile.ZipFile(target) as z:
        pm.need(set(z.namelist())==set(m['files'])|{'manifest.json'} and z.testzip() is None,'HOLD_ZIP_INTEGRITY')
        z.extractall(extracted)
    pm.need(pm.verify(extracted)==m,'HOLD_ZIP_RESTORE')
    digest=pm.sha(target)
    (out/(NAME+'.sha256')).write_text(digest+'  '+NAME+'\n',encoding='ascii')
    receipt=dict(stage='G16.9R',source=source,artifact=NAME,sha256=digest,bytes=target.stat().st_size,
                 python=m['python'],files=len(m['files']),source_files=count,engine_archive_sha256=m['engine_archive_sha256'],
                 manifest_sha256=pm.sha(extracted/'manifest.json'),restore='PASS',model_included=False,physical_qualification='NOT_RUN')
    (out/'build-evidence.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('G169R_BUILD '+json.dumps(receipt,sort_keys=True),flush=True)
    return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path);p.add_argument('--source',required=True)
    a=p.parse_args();build(a.out,a.source)

if __name__=='__main__':main()

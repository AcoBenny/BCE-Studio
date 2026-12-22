"""Single Windows R2.1 build, durable public experimental candidate and receipt."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT/"app"
OUT = APP/"native"
TEMP = Path(os.environ["RUNNER_TEMP"])/("ar02d-"+os.environ["GITHUB_RUN_ID"])
MEM = ROOT/"research/bce-executable-memory"
R21 = MEM/"BCE-022-R2.1"
CRATE = MEM/"BCE-022-R2/native/BCE-011-D"
C25 = ROOT/"research/mb2-neural/c25"
sys.path.insert(0,str(C25))
import install_core as core
import native_admission as gate
import native_stage

def run(*a, capture=False, cwd=ROOT, timeout=600):
    return sp.run([str(x) for x in a], cwd=cwd, check=True, timeout=timeout,
        stdout=sp.PIPE if capture else None).stdout
def read(p): return json.loads(p.read_bytes())
def write(p,obj): p.write_bytes(core.canonical(obj))
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*a,cwd=ROOT): return run("git",*a,capture=True,cwd=cwd).decode().strip()
def branch(): return "refs/heads/development/bce-llm-converter"
def remote(): return git("ls-remote","origin",branch()).split()[0]
def preflight():
    assert git("rev-parse","HEAD")==os.environ["GITHUB_SHA"]==remote()
    run("gh","auth","setup-git")
    run("git","push","--dry-run","origin","HEAD:"+branch())
    print("AR02D destination preflight PASS",flush=True)

def notices(meta):
    rows=[]; parts=["BCE Rust R2.1 public experimental candidate. Owner authorized public storage; independent rights and distribution qualification HOLD. No Windows DLL redistribution.\n"]
    for p in sorted(meta["packages"],key=lambda x:x["name"]):
        row={k:p[k] for k in ("name","version","license","source")}
        rows.append(row)
        parts.append("\n===== "+p["name"]+" "+p["version"]+" | "+str(p["license"])+" =====\n")
        if not p["source"]:
            parts.append("BCE internal source; owner-authorized experimental publication only.\n")
            continue
        assert p["source"]=="registry+https://github.com/rust-lang/crates.io-index" and p["license"] in {"Apache-2.0 OR MIT","MIT OR Apache-2.0","MIT/Apache-2.0","MIT","Unlicense OR MIT"}
        folder=Path(p["manifest_path"]).parent
        files={f for f in folder.iterdir() if f.is_file() and f.name.upper().startswith(("LICENSE","LICENCE","COPYING","COPYRIGHT","NOTICE","UNLICENSE"))}
        if p.get("license_file"):
            files.add(folder/p["license_file"])
        assert files, "Missing packaged license texts: "+p["name"]
        for f in sorted(files):
            assert f.is_file() and f.stat().st_size<=262144
            parts.append(f.name+"\n"+f.read_text(encoding="utf-8",errors="strict")+"\n")
        if p["name"]=="libsqlite3-sys":
            sqlite=folder/"sqlite3/sqlite3.c"
            assert sqlite.is_file()
            with sqlite.open(encoding="utf-8",errors="replace") as f:
                parts.append("Bundled SQLite source copyright header:\n"+"".join(f.readline() for _ in range(55)))
    return rows, "".join(parts).encode("utf-8")

def build():
    TEMP.mkdir()
    assert not OUT.exists() and not (APP/"native-product.json").exists(), "Existing candidate"
    run(sys.executable,"-B",MEM/"BCE-013/restore_frozen.py")
    generated=json.loads(run(sys.executable,"-B",R21/"prepare_r21.py",capture=True))
    assert generated==read(R21/"generated.json") and len(generated["frozen_r2"])==14 and len(generated["derived"])==2
    assert core.digest(core.canonical(generated))==gate.GENERATED
    lock=digest(CRATE/"Cargo.lock"); assert lock==gate.LOCK
    manifest=CRATE/"Cargo.toml"
    run("cargo","fetch","--locked","--manifest-path",manifest)
    meta=json.loads(run("cargo","metadata","--manifest-path",manifest,"--locked","--offline","--filter-platform","x86_64-pc-windows-msvc","--format-version","1",capture=True))
    rows,notice=notices(meta)
    assert len(rows)==35, len(rows)
    print("AR02D license source texts collected",len(rows),flush=True)
    t=time.monotonic()
    run("cargo","build","--manifest-path",manifest,"--locked","--offline","--release")
    raw=CRATE/"target/release/bce-native-runtime.exe"
    stage=native_stage.materialize(raw,TEMP/"stage",digest(raw))
    del stage["path"]
    exe=TEMP/"stage/engine.exe"
    vswhere=Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio/Installer/vswhere.exe"
    vs=Path(run(vswhere,"-latest","-products","*","-requires","Microsoft.VisualStudio.Component.VC.Tools.x86.x64","-property","installationPath",capture=True).decode().strip())
    dumpbin=next(p for p in sorted((vs/"VC/Tools/MSVC").glob("*/bin/Hostx64/x64/dumpbin.exe"),reverse=True) if p.is_file())
    imports=run(dumpbin,"/DEPENDENTS",exe,capture=True).decode(errors="replace")
    dlls=re.findall(r"^\s+([A-Za-z0-9._-]+\.dll)\s*$",imports,re.M|re.I)
    assert dlls and all(x.lower() in {"kernel32.dll","ntdll.dll","vcruntime140.dll"} or x.lower().startswith(("api-ms-win-crt-","api-ms-win-core-")) for x in dlls), "Unexpected DLL"
    OUT.mkdir()
    shutil.copyfile(exe,OUT/"engine.exe")
    (OUT/"NOTICES.txt").write_bytes(notice)
    q={"schema":"BCE_AR02B_runner_receipt_v1","source":os.environ["GITHUB_SHA"],"run_id":os.environ["GITHUB_RUN_ID"],"pe":"x64 PE32+ PASS","build":{"sha256":stage["sha256"],"bytes":stage["bytes"],"lock_sha256":lock,"generated":generated,"rustc":run("rustc","-Vv",capture=True).decode().strip(),"cargo":run("cargo","--version",capture=True).decode().strip(),"duration_seconds":round(time.monotonic()-t,3)},"stage":stage,"dependency_inventory":rows,"direct_imports":dlls,"independent_rights":"HOLD","physical":"HOLD","scope":"PUBLIC_EXPERIMENTAL"}
    write(OUT/"build.json",q)
    print("AR02D BUILD_PASS",stage["sha256"],stage["bytes"],flush=True)

def publish(paths,message):
    expected=git("rev-parse","HEAD")
    assert expected==remote(), "Branch changed; no overwrite"
    run("git","add","--",*paths)
    run("git","-c","user.name=BCE experimental build","-c","user.email=41898282+github-actions[bot]@users.noreply.github.com","commit","-m",message+" [skip ci]")
    commit=git("rev-parse","HEAD")
    run("git","push","origin","HEAD:"+branch())
    assert remote()==commit, "Remote commit not observed"
    return commit

def recover(commit):
    # Separate Git repository; force an actual network fetch and blob materialization.
    target=TEMP/("readback-"+commit[:12])
    target.mkdir()
    run("git","init",cwd=target)
    run("git","remote","add","origin","https://github.com/AcoBenny/BCE-Studio.git",cwd=target)
    run("git","fetch","--depth","1","--filter=blob:none","origin",commit,cwd=target)
    q=read(OUT/"build.json")
    for name in ("engine.exe","build.json","NOTICES.txt"):
        b=run("git","show",commit+":app/native/"+name,capture=True,cwd=target)
        assert b==(OUT/name).read_bytes(), "Remote bytes mismatch: "+name
        if name=="engine.exe":
            verified=target/"engine.exe"
            verified.write_bytes(b)
            gate.check_pe(verified,q["build"]["bytes"],q["build"]["sha256"])
    print("AR02D REMOTE_READBACK_PASS",commit,q["build"]["sha256"],flush=True)

def save_build():
    assert git("check-attr","filter","--","app/native/engine.exe").endswith("unspecified")
    commit=publish(["app/native/engine.exe","app/native/build.json","app/native/NOTICES.txt"],"build(bce): retain R2.1 public experimental binary; not admitted")
    recover(commit)
    (TEMP/"custody.txt").write_text(commit,encoding="ascii")

def qualify():
    q=read(OUT/"build.json")
    assert (TEMP/"custody.txt").exists()
    exe=OUT/"engine.exe"; sha=q["build"]["sha256"]
    q["paired"]=json.loads(run(sys.executable,"-B",APP/"native_qualification.py","--paired","--exe",exe,"--sha256",sha,capture=True))
    report=run(sys.executable,"-B","-u",R21/"native_checks_r21.py","--exe",exe,capture=True).decode()
    print(report,flush=True)
    q["recovery"]=json.loads(next(x.split("BCE022_R2_CHECKS ",1)[1] for x in report.splitlines() if x.startswith("BCE022_R2_CHECKS ")))
    q["runner_status"]="success"
    q["custody_commit"]=(TEMP/"custody.txt").read_text(encoding="ascii")
    gate.check_qualification(q,q["source"],sha,q["build"]["bytes"])
    write(OUT/"qualification.json",q)
    print("AR02D PAIRED_RECOVERY_PASS",sha,flush=True)

def probe():
    import native_runtime
    q=read(OUT/"qualification.json")
    p={"schema":"BCE-AR02D-EXPERIMENTAL-1","scope":"PUBLIC_EXPERIMENTAL","source_commit":q["source"],"files":{name:{"bytes":(OUT/name).stat().st_size,"sha256":digest(OUT/name)} for name in native_runtime.FILES}}
    write(APP/"native-product.json",p)
    try:
        run(sys.executable,"-B",APP/"ar02d_product_probe.py")
    except BaseException:
        (APP/"native-product.json").unlink(missing_ok=True)
        raise

def save_result():
    paths=["app/native/qualification.json"]
    if (APP/"native-product.json").exists() and (APP/"native-product-evidence.json").exists():
        paths+=["app/native-product.json","app/native-product-evidence.json","app/native-c25-manifest.json"]
        commit=publish(paths,"feat(bce): admit verified R2.1 Rust Native experimental product")
        recover(commit)
    else:
        commit=publish(paths,"test(bce): exact R2.1 qualification; product admission held")
    print("AR02D FINAL_COMMIT",commit,flush=True)

if __name__=="__main__":
    {"preflight":preflight,"build":build,"save-build":save_build,"qualify":qualify,"probe":probe,"save-result":save_result}[sys.argv[1]]()

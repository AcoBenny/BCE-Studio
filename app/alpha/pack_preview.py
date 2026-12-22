"""Owner-only, source ZIP composition; no dependency acquisition or build."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
BRANCH="development/bce-llm-converter"
BRAIN="research/mb2-neural/c15/tiny-mixed.bcebrain"
BRAIN_SHA="233d66c6f77a4715cf05bda75e6551b014e416077eff3cf143c371667429d911"
GGUF_SHA="4eb9bb6c24bfc58e2ccd7e857ba8d464149041f837f6893ea954e10b7468e3b6"
def sha(raw): return hashlib.sha256(raw).hexdigest()
def git(*args): return subprocess.check_output(["git","-C",str(ROOT),*args])
def pack(output,commit):
    if git("branch","--show-current").decode().strip()!=BRANCH:
        raise ValueError("wrong branch")
    if git("rev-parse","HEAD").decode().strip()!=commit:
        raise ValueError("exact committed source required")
    def blob(path): return git("show",commit+":"+path)
    pins=json.loads(blob("app/pins.json"));conv=json.loads(blob("app/converter-pins.json"))
    paths=["app/"+p for p in ("launch.py","start_center.py","win_supervision.py","arena_service.py","arena_workspace.py","arena_converter.py","pins.json","converter-pins.json","converter.html","converter.css","converter.js","LICENSE.txt","NOTICES.txt","README.md")]
    paths+=["research/bce-executable-memory/"+p for p in pins]
    paths+=["research/bce-executable-memory/BCE-FCR015/"+p for p in conv]
    paths+=["research/mb2-neural/c25/"+p for p in ("installer_cli.py","installer_ui.py","lifecycle.py","install_core.py","windows_shell.py","windows_installer.py","assembly.py","package_inventory.py")]
    paths += [BRAIN,"research/mb2-neural/c15/README.md"]
    paths += ["app/tests/"+p for p in ("test_arena_integration.py","test_converter_integration.py","test_gguf_integration.py","test_start_center.py")]
    paths += ["app/alpha/"+p for p in ("bootstrap-lock.json","bootstrap.ps1","install_numpy.py","diagnostic.py","telemetry.py","README.md","Start_BCE.cmd","Run_Diagnostic.cmd","Start_BCE_Reuse.cmd")]
    data={p:blob(p) for p in paths}
    for prefix,mapping in (("research/bce-executable-memory/",pins),("research/bce-executable-memory/BCE-FCR015/",conv)):
        for path,meta in mapping.items():
            raw=data[prefix+path]
            if len(raw)!=meta["size"] or sha(raw)!=meta["sha256"]: raise ValueError("pin mismatch")
    if sha(data[BRAIN])!=BRAIN_SHA: raise ValueError("fixture identity")
    # Use exact existing fixture extraction implementation from the committed
    # converter sources; require exact local bytes for the imported modules.
    engine=ROOT/"research/bce-executable-memory/BCE-FCR015"
    for path in conv:
        if (engine/path).read_bytes()!=data["research/bce-executable-memory/BCE-FCR015/"+path]:
            raise ValueError("dirty converter input")
    sys.path.insert(0,str(engine))
    import studio_product as sp
    with tempfile.TemporaryDirectory(prefix="bce-preview-") as tmp:
        f=Path(tmp)/"source.bcebrain";f.write_bytes(data[BRAIN])
        g=Path(tmp)/"tiny.gguf"
        if sp.fixture_source(f,g)!=GGUF_SHA or sha(g.read_bytes())!=GGUF_SHA:raise ValueError("synthetic GGUF")
        data["demo/tiny.gguf"]=g.read_bytes()
    data["demo/tiny-mixed.bcebrain"]=data[BRAIN]
    for name in ("Start_BCE.cmd","Run_Diagnostic.cmd","Start_BCE_Reuse.cmd"):
        data[name]=data["app/alpha/"+name].replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    data["CITESTE.txt"]=(f"""BCE ALPHA AUTOMATION - OWNER SOURCE PREVIEW / HOLD_REFERENCE
Cod sursa: {commit}
1. Dezarhiveaza complet intr-un folder propriu, de exemplu C:\\BCE-Alpha.
2. Daca ai runtime-ul recuperat, extrage ACEST folder in BCE-Alpha si ruleaza
   Start_BCE_Reuse.cmd (fara descarcare). Pentru instalare noua:
   Dublu click Start_BCE.cmd. Pe Windows x64, confirma prima descarcare
   (Y). uv, Python 3.12.16 si NumPy 2.5.5 raman in folderul privat BCE.
   Fara administrator, PATH, WSL, Hyper-V, instalare globala sau modele mari.
3. Asteapta testele. Se genereaza BCE_Diagnostic_<id>.zip (sau Error).
   Trimite doar ultimul ZIP. Acesta contine date hardware si rezultate
   sintetice, nu datele tale, prompturi personale sau modele reale.
4. Daca testele trec, Start Center se deschide. Alege un workspace separat
   (de exemplu C:\\BCE-Test-Data), nu in folderul BCE-Alpha.
5. Pentru diagnostic ulterior, dublu click Run_Diagnostic.cmd. Nu
   descarca din nou daca mediul privat verificat exista; fara retry automat.
6. Symbolic Reference poate fi testat fara model. Demo Brain:
   demo/tiny-mixed.bcebrain
   SHA256: {BRAIN_SHA}
   Profil alpha, budget 4 MiB, Create numai prima pornire; prompt ab, limit 3.
   GGUF sintetic demo/tiny.gguf, SHA256: {GGUF_SHA}
   Selecteaza destinatia .bcebrain in afara preview-ului si workspace-ului.
   Modelul demo NU este chatbot; motorul GPU nu este calificat.
7. Daca bootstrap esueaza, nu sterge nimic automat, trimite ZIP-ul HOLD.
   Datele se pastreaza separat. Nu folosi Symbolic Native (engine absent).
   Fara instalator EXE; pachetul contine numai sursa si scripturile.
   Testarea fizica Windows, download/instalare dependente si GPU: NOT_RUN
   pana la executia ta. Nu sunt necesare alte formulare manuale.
""").encode("utf-8")
    data["PREVIEW_MANIFEST.json"]=(json.dumps({"schema":"BCE-ALPHA-SOURCE-PREVIEW-1","source_commit":commit,
        "files":{p:sha(raw) for p,raw in sorted(data.items())}},sort_keys=True,indent=2)+"\n").encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for path,raw in sorted(data.items()): z.writestr("BCE-Alpha-Next/"+path,raw)
    with zipfile.ZipFile(output) as z:
        if z.testzip() is not None or len(z.namelist())!=len(data): raise OSError("archive integrity")
        for path,raw in data.items():
            if z.read("BCE-Alpha-Next/"+path)!=raw: raise OSError("archive readback")
    print(output,output.stat().st_size,sha(output.read_bytes()),len(data),"files")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--commit",required=True);p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();pack(a.output,a.commit)

"""Bounded hosted evidence runner for a separately authorized CI invocation."""
import argparse,base64,gzip,hashlib,json,platform,sys,tempfile,traceback
from pathlib import Path
import qualify_r2 as Q
from native_checks import checks

def emit(event,**fields):print('BCE022_R2 '+json.dumps({'event':event,**fields},sort_keys=True,allow_nan=False),flush=True)
def evidence(stage,value):
    raw=json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode();encoded=base64.b64encode(gzip.compress(raw,mtime=0)).decode();chunks=[encoded[i:i+3000] for i in range(0,len(encoded),3000)]
    emit('evidence',stage=stage,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),chunks=len(chunks))
    for i,chunk in enumerate(chunks):print(f'BCE022_R2_RAW {stage} {i+1}/{len(chunks)} {chunk}',flush=True)
def summary(v):return {k:v[k] for k in ('capacity','imported','benchmark','lifecycle_ms','base_unchanged','publication_failure_isolated','transfer','scenarios','revoked','reuse')}
def main():
    p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);exe=p.parse_args().exe.resolve();Q.require(exe.is_file(),'Native executable missing; no fallback');emit('host',host=platform.platform(),python=sys.version,exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),generated=Q.GENERATED)
    results={};failed=[]
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);(root/'bulk').mkdir()
        for stage,op in [('bulk_checks',lambda:checks(exe,root/'bulk')),('recovery',lambda:Q.native_crash(exe,root/'recovery')),('reference',lambda:Q.lifecycle(root/'reference',full=True)),('native',lambda:Q.lifecycle(root/'native',exe,full=True))]:
            emit('start',stage=stage)
            try:
                value=op();results[stage]=value;emit('pass',stage=stage,result=summary(value) if stage in ('reference','native') else value);evidence(stage,value)
            except Exception as exc:failed.append({'stage':stage,'reason':str(exc)});emit('fail',stage=stage,reason=str(exc));traceback.print_exc()
    parity='NOT_RUN'
    if 'reference' in results and 'native' in results:
        l,r=({k:v for k,v in results[s].items() if k not in ('benchmark','lifecycle_ms')} for s in ('reference','native'));parity='PASS' if l==r else 'FAIL'
        if parity!='PASS':failed.append({'stage':'parity','keys':[k for k in sorted(l.keys()|r.keys()) if l.get(k)!=r.get(k)]})
    emit('final',parity=parity,failures=failed,qualification='PASS_IN_SCOPE' if not failed and parity=='PASS' else 'HOLD');return int(bool(failed) or parity!='PASS')
if __name__=='__main__':raise SystemExit(main())

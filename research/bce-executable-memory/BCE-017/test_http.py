"""Actual local API, no browser-policy bypass. All data are disposable user-data examples."""
import http.client,json,re,subprocess,sys,tempfile
from pathlib import Path

def main():
    n=0
    def ck(ok,name):
        nonlocal n
        if not ok:raise AssertionError(name)
        n+=1;print('PASS',name,flush=True)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);p=subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('studio.py')),'--reference','--data',str(d/'db')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            url=p.stdout.readline().strip();ck(url.startswith('http://127.0.0.1:'),'loopback endpoint');host=url.split('//')[1]
            def req(method,path,data=None,headers=None,raw=None):
                c=http.client.HTTPConnection(host,timeout=10)
                try:
                    c.request(method,path,body=raw if raw is not None else json.dumps(data).encode() if data is not None else None,headers=headers or {});r=c.getresponse();return r.status,r.read(),dict(r.getheaders())
                finally:c.close()
            code,body,h=req('GET','/');ck(code==200 and "frame-ancestors 'none'" in h['Content-Security-Policy'],'page and CSP');token=re.search(rb'content="([A-Za-z0-9_-]{43})"',body)[1].decode();hdr={'Content-Type':'application/json','Origin':url,'X-BCE-Session':token}
            def get():
                code,raw,_=req('GET','/state',headers=hdr);assert code==200;return json.loads(raw)
            def post(path,data):
                code,raw,_=req('POST',path,data,hdr);return code,json.loads(raw)
            ck(req('GET','/state')[0]==404,'state requires session');ck(req('GET','/',headers={'Host':'evil.example'})[0]==403,'foreign host denied');ck(req('POST','/preview',{},hdr|{'Origin':'https://evil.example'})[0]==403,'foreign origin denied');ck(req('POST','/preview',{},hdr|{'X-BCE-Session':'bad'})[0]==403,'bad token denied');ck(req('POST','/preview',{},hdr|{'Content-Type':'text/plain'})[0]==400,'wrong content type denied');ck(req('GET','/../studio.py',headers={'X-BCE-Session':token})[0]==404,'no file exposure');ck(req('POST','/preview',headers=hdr,raw=b'{"source":"a","source":"b","facts":[]}')[0]==400,'duplicate JSON key rejected');ck(req('POST','/preview',headers=hdr,raw=b'x'*16385)[0]==400,'oversize rejected')
            empty=get();ck(empty['active']==0 and empty['engine']=='Python reference','empty reference workspace');data={'source':'User-owned application QA data <literal text>','facts':[['voltage','c1','30'],['resistance','c1','5'],['edge','a','b'],['edge','b','c']],'rules':['ohm-current','electrical-power','reach-direct','reach-recursive']};code,preview=post('/preview',data);ck(code==200 and preview['count']==8,'8-entry preview');ck(get()['revision']==empty['revision'],'preview does not mutate');ck(post('/commit',{'data':data,'digest':preview['digest'],'rights':False})[0]==400,'rights gate');ck(post('/commit',{'data':data,'digest':'0'*64,'rights':True})[0]==400,'digest gate');ck(post('/commit',{'data':data,'digest':preview['digest'],'rights':True})[0]==200,'confirmed import');s=get();ck(s['active']==8 and s['roots'][0]==8 and len(s['roots'])==64,'actual root counts');ck(s['parent']==empty['revision'],'revision chain');ck(all(c['source']==data['source'] for c in s['cells']),'provenance retained');ck(post('/commit',{'data':data,'digest':preview['digest'],'rights':True})[0]==400,'replay rejected');code,result=post('/query',['power','c1','?v']);ck(code==200 and result['status']=='OK' and result['verified'] and result['matches']==[['power','c1','180']],'actual arithmetic query');ck(len(result['proof'])==4 and all(x['source']==data['source'] for x in result['proof']),'exact proof with source');ck(get()['revision']==s['revision'],'query read only');code,reach=post('/query',['reach','a','c']);ck(code==200 and reach['verified'] and reach['matches']==[['reach','a','c']],'graph reach');ck(post('/query',['power','?x','?v'])[0]==400,'unbounded first variable rejected');ck(post('/preview',{'source':'owner','facts':[['resistance','x','0']]})[0]==400,'zero resistance rejected');ck(post('/preview',{'source':'owner','facts':[],'rules':['arbitrary']})[0]==400,'arbitrary rule rejected');ck(post('/revoke',{'id':s['cells'][0]['id'],'revision':empty['revision']})[0]==400,'stale revoke rejected');ck(post('/revoke',{'id':s['cells'][0]['id'],'revision':s['revision']})[0]==200,'explicit revoke');code,unknown=post('/query',['power','c1','?v']);ck(code==200 and unknown['status']=='UNKNOWN' and not unknown['verified'] and not unknown['proof'],'revoked proof not reused');final=get();ck(final['active']==7 and final['total']==8,'retained inactive history');ck(final['last']['op']=='query','real diagnostics');ck(req('GET','/studio.js')[0]==200 and req('GET','/studio.css')[0]==200,'local assets served');Path('offline_observations.json').write_text(json.dumps({'state':s,'query':result,'reach':reach,'after_revoke':final},ensure_ascii=False,indent=2),encoding='utf-8')
        finally:
            p.terminate();p.wait(timeout=10)
    print('TOTAL',n,flush=True)
if __name__=='__main__':main()

"""Actual HTTP and Chromium integration, isolated local workspace; no models."""
import http.client,json,re,subprocess,sys,tempfile,time
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    n=0
    def ck(ok,desc):
        nonlocal n
        if not ok:raise AssertionError(desc)
        n+=1;print('PASS',desc,flush=True)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);p=subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('studio.py')),'--reference','--data',str(d/'db')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            url=p.stdout.readline().strip();ck(url.startswith('http://127.0.0.1:'),'loopback endpoint');host=url.split('//')[1]
            def req(method,path,data=None,headers=None):
                c=http.client.HTTPConnection(host,timeout=5)
                try:
                    c.request(method,path,body=json.dumps(data).encode() if data is not None else None,headers=headers or {});r=c.getresponse();return r.status,r.read(),dict(r.getheaders())
                finally:c.close()
            code,body,h=req('GET','/');ck(code==200 and "frame-ancestors 'none'" in h['Content-Security-Policy'],'page and CSP');token=re.search(rb'content="([A-Za-z0-9_-]{43})"',body)[1].decode();hdr={'Content-Type':'application/json','Origin':url,'X-BCE-Session':token}
            ck(req('GET','/state')[0]==404,'state requires session');ck(req('GET','/',headers={'Host':'evil.example'})[0]==403,'foreign host denied');ck(req('POST','/preview',{},hdr|{'Origin':'https://evil.example'})[0]==403,'foreign origin denied');ck(req('POST','/preview',{},hdr|{'X-BCE-Session':'bad'})[0]==403,'bad token denied');ck(req('POST','/preview',{},hdr|{'Content-Type':'text/plain'})[0]==400,'wrong content type denied');ck(req('POST','/preview',{'source':'owner','facts':[['edge','a','b']]},hdr)[0]==200,'preview HTTP');ck(req('POST','/commit',{'data':{},'digest':'x','rights':False},hdr)[0]==400,'rights confirmation enforced');ck(req('GET','/../studio.py',headers={'X-BCE-Session':token})[0]==404,'no file exposure')
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':720});errs=[];external=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:external.append(r.url) if not r.url.startswith(url+'/') else None);page.on('dialog',lambda dialog:dialog.accept());page.goto(url);page.wait_for_function("document.getElementById('active').textContent==='0 / 256'");ck(page.locator('#engine').inner_text()=='Python reference','honest mode label');page.screenshot(path='desktop.png')
                page.locator('[data-panel=import]').click();data={'source':'User-owned application QA data <literal text>','facts':[['voltage','c1','30'],['resistance','c1','5'],['edge','a','b'],['edge','b','c']],'rules':['ohm-current','electrical-power','reach-direct','reach-recursive']};page.locator('#data').fill(json.dumps(data));page.locator('#preview').click();page.wait_for_function("document.getElementById('notice').textContent.includes('Previzualizare')");ck(page.locator('#commit').is_disabled(),'preview alone does not grant write');ck(page.locator('#active').inner_text()=='0 / 256','no preview mutation');page.locator('#rights').check();page.locator('#commit').click();page.wait_for_function("document.getElementById('active').textContent==='8 / 256'");ck(True,'8 explicit cells imported');page.locator('[data-panel=galaxy]').click();ck(page.locator('#matrix button').count()==64 and page.locator('#matrix button').first.inner_text()=='0:8','actual memory map');ck(page.locator('#root-cells .cell').count()==8,'root drilldown');page.screenshot(path='galaxy.png')
                page.locator('[data-panel=playground]').click();page.locator('#run').click();page.wait_for_function("document.getElementById('query-status').textContent.startsWith('OK')");ck('180' in page.locator('#result').inner_text() and 'User-owned' in page.locator('#proof').inner_text(),'actual composed proof and source');page.screenshot(path='playground.png');page.locator('#goal').fill('["reach","a","c"]');page.locator('#run').click();page.wait_for_function("document.getElementById('result').textContent.includes('reach')");ck('Dovad' in page.locator('#query-status').inner_text(),'graph reach proof');page.locator('[data-panel=knowledge]').click();page.locator('#filter').fill('voltage');ck(page.locator('#cells .cell').count()>=1,'knowledge filter');page.locator('#cells .cell').first.get_by_role('button',name='Revocă').click();page.wait_for_function("document.getElementById('active').textContent==='7 / 256'");ck(True,'explicit revoke');page.locator('[data-panel=playground]').click();page.locator('#goal').fill('["power","c1","?v"]');page.locator('#run').click();page.wait_for_function("document.getElementById('query-status').textContent.startsWith('UNKNOWN')");ck('Neverificat' in page.locator('#query-status').inner_text(),'revocation removes old proof');page.locator('[data-panel=lab]').click();ck('Python reference' in page.locator('#diagnostics').inner_text(),'real diagnostics');page.reload();page.wait_for_function("document.getElementById('active').textContent==='7 / 256'");ck(True,'refresh persists');page.set_viewport_size({'width':393,'height':851});ck(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'mobile no horizontal overflow');page.screenshot(path='mobile.png');ck(not errs,'no JS runtime exceptions');ck(not external,'no external browser request');browser.close()
        finally:
            p.terminate();p.wait(timeout=10)
    print('TOTAL',n,flush=True)
if __name__=='__main__':main()

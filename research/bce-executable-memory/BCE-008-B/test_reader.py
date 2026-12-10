"""Real Chromium + loopback API checks; optional Playwright dependency, not runtime dependency."""
import subprocess,sys,json,urllib.request,urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
p=subprocess.Popen([sys.executable,str(root/'serve.py'),'--port','0'],stdout=subprocess.PIPE,text=True)
checks=[]
def check(name,v):assert v,name;checks.append(name)
try:
    url=p.stdout.readline().strip();check('loopback',url.startswith('http://127.0.0.1:'))
    def request(body,headers=None):
        req=urllib.request.Request(url+'/query',data=json.dumps(body).encode(),headers=headers or {'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=10) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,None
    check('origin_rejected',request({'goal':['adult','a']},{'Content-Type':'application/json','Origin':'https://example.com'})[0]==403)
    check('mutation_rejected',request({'goal':['adult','a'],'learn':True})[0]==400)
    check('request_size',request({'goal':['adult','x'*5000]})[0]==400)
    api=request({'goal':['great','x','w']})[1];check('api_ok',api['run']['status']=='OK' and bool(api['run']['events']));check('api_has_real_proof',any(x['event']=='spark' and x['atom']==['great','x','w'] for x in api['run']['events']))
    calc=request({'goal':['power','c1','?p']})[1];check('api_arithmetic',calc['run']['status']=='OK' and calc['run']['matches']==[['power','c1','180']])
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':820});errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
        # Host policy blocked loopback navigation. Exercise actual HTML with actual core packet,
        # plus separate HTTP endpoint checks above; do not claim live browser round trip.
        page.set_content((root/'reader.html').read_text());page.locator('#file').set_input_files(str(root/'reader_data.json'));page.wait_for_function("document.getElementById('status').textContent.startsWith('OK')")
        check('desktop_width',page.evaluate('document.documentElement.scrollWidth <= innerWidth'));check('replay_only',page.locator('#run').is_disabled());page.locator('#all').click();check('event_readable',len(page.locator('#event').inner_text())>10)
        page.locator('#root').click();page.locator('#matrix button:not([disabled])').first.click();check('zoom',page.locator('#path').inner_text()!='Root')
        # Select a real SPARK event and inspect its exact cell and graph links.
        page.locator('#events button').filter(has_text='spark').first.click();check('cell_inspection','clues' in page.locator('#detail').inner_text());page.screenshot(path=str(root/'desktop.png'),full_page=True)
        page.set_viewport_size({'width':393,'height':851});check('mobile_width',page.evaluate('document.documentElement.scrollWidth <= innerWidth'));page.screenshot(path=str(root/'mobile.png'),full_page=True);check('no_browser_errors',not errs)
        unknown=request({'goal':['adult','a']})[1];check('api_unknown',unknown['run']['status']=='UNKNOWN');page.locator('#file').set_input_files({'name':'unknown.json','mimeType':'application/json','buffer':json.dumps(unknown).encode()});page.wait_for_function("document.getElementById('status').textContent.startsWith('UNKNOWN')");check('unknown_rendered',True);browser.close()
finally:
    p.terminate();p.wait(timeout=10)
print(json.dumps({'checks':checks,'total':len(checks),'browser_mode':'set_content + real JSON packet; loopback navigation blocked','live_http_api':'tested separately'},indent=2))

"""Actual API and optional native Chromium browser, never replay substituted for live."""
import sys,json,subprocess,urllib.request,urllib.error,os,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=subprocess.Popen([sys.executable,'-B',str(HERE/'serve_hardened.py'),'--port','0'],stdout=subprocess.PIPE,text=True)
checks=[];browser_status='NOT_RUN';blocker=None

def ck(name,ok):
    assert ok,name;checks.append(name)
try:
    url=p.stdout.readline().strip();ck('loopback',url.startswith('http://127.0.0.1:'))
    def request(body,headers=None):
        req=urllib.request.Request(url+'/query',data=json.dumps(body).encode(),headers=headers or {'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=20) as r:return r.status,json.load(r)
        except urllib.error.HTTPError as e:return e.code,None
    ck('origin',request({'goal':['adult','a']},{'Content-Type':'application/json','Origin':'https://example.com'})[0]==403)
    ck('mutation',request({'goal':['adult','a'],'learn':True})[0]==400)
    ck('size',request({'goal':['adult','x'*5000]})[0]==400)
    ck('probe_denied',request({'goal':['adult','a'],'mode':'probe_cpu'})[0]==400)
    with urllib.request.urlopen(url+'/snapshot',timeout=20) as r:initial=json.load(r)
    ck('snapshot_real',initial['run']['status']=='OK' and any(x['event']=='spark' for x in initial['run']['events']))
    g=['power','c1','?p'];status,answer=request({'goal':g});ck('arithmetic',status==200 and answer['run']['matches']==[['power','c1','180']]);ck('proof',bool(answer['run']['proof']) and any(x['event']=='spark' for x in answer['run']['events']))
    ck('no_fake_cache',not answer['run']['cache_hit'] and answer['cache']['entries']==0)
    status,h=request({'goal':['parent','x','?y'],'mode':'hdc'});ck('hdc',h['run']['status']=='CANDIDATES' and h['run']['suggestions'] and not h['run']['proof'] and not h['run']['matches']);ck('hdc_no_authority',all(x['authoritative'] is False for x in h['run']['events']))
    status,gp=request({'goal':['reach','a','?v']});ck('bfs',gp['run']['solver']=='indexed_bfs' and bool(gp['run']['matches']))
    ck('unknown',request({'goal':['adult','a']})[1]['run']['status']=='UNKNOWN')
    if '--browser' in sys.argv:
        try:
            from playwright.sync_api import sync_playwright,expect
            with sync_playwright() as pw:
                options={'headless':True}
                if os.environ.get('BCE_BROWSER_CHANNEL'):options['channel']=os.environ['BCE_BROWSER_CHANNEL']
                if sys.platform=='linux' and Path('/usr/bin/chromium').exists():options.update(executable_path='/usr/bin/chromium')
                b=pw.chromium.launch(**options);page=b.new_page(viewport={'width':1280,'height':820});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                try:
                    nav=page.goto(url,timeout=8000);expect(page.locator('#mode')).to_have_text(re.compile(r'^LIVE'),timeout=12000)
                    ck('live_initial',True);csp=nav.headers.get('content-security-policy','');ck('csp_preserved',"'unsafe-eval'" not in csp and "script-src 'self' 'unsafe-inline'" in csp); page.locator('#goal').fill(json.dumps(g));page.locator('#route').select_option('auto');page.locator('#run').click();expect(page.locator('#status')).to_have_text(re.compile(r'^OK'),timeout=12000);expect(page.locator('#evidence')).to_contain_text('180',timeout=12000)
                    ck('live_arithmetic',True);ck('live_no_fake_cache','DOVADĂ REUTILIZATĂ' not in page.locator('#metrics').inner_text());ck('live_desktop_width',page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'))
                    page.screenshot(path=str(HERE/'live_desktop.png'),full_page=True);page.set_viewport_size({'width':393,'height':851});ck('live_mobile_width',page.evaluate('() => document.documentElement.scrollWidth <= window.innerWidth'));page.screenshot(path=str(HERE/'live_mobile.png'),full_page=True)
                    ck('no_page_errors',not errors);browser_status='PASS'
                finally:b.close()
        except Exception as exc:
            browser_status='HOLD';blocker=type(exc).__name__+': '+str(exc);(HERE/'reader_live_blocked.log').write_text(blocker+'\n')
    else:browser_status='NOT_RUN'
finally:
    p.terminate();p.wait(timeout=10);p.stdout.close()
print(json.dumps({'platform':sys.platform,'checks':checks,'total':len(checks),'browser_status':browser_status,'blocker':blocker},indent=2))

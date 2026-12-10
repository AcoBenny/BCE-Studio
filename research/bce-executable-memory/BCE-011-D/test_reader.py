import json,os,sys,subprocess,urllib.request,urllib.error,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
p=subprocess.Popen([sys.executable,'-B',str(HERE/'serve.py'),sys.argv[1],'--port','0'],stdout=subprocess.PIPE,text=True)
checks=[];browser='NOT_RUN'
def ck(k,v):assert v,k;checks.append(k)
try:
    url=p.stdout.readline().strip();ck('loopback',url.startswith('http://127.0.0.1:'))
    def req(body,headers=None):
        r=urllib.request.Request(url+'/query',data=json.dumps(body).encode(),headers=headers or {'Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(r,timeout=20) as f:return f.status,json.load(f)
        except urllib.error.HTTPError as e:return e.code,None
    ck('origin',req({'goal':['reach','a','c']},{'Content-Type':'application/json','Origin':'https://example.com'})[0]==403);ck('mutation',req({'goal':['reach','a','c'],'learn':True})[0]==400);ck('too_big',req({'goal':['reach','a','x'*5000]})[0]==400)
    status,r=req({'goal':['power','c1','?p']});ck('actual_math',status==200 and r['matches']==[['power','c1','180']]);ck('proof',bool(r['proof']) and any(e['event']=='spark' for e in r['events']));ck('no_fake_cache',r['cache_hit']==False)
    status,r=req({'goal':['reach','a','c'],'route':'tree'});ck('tree',r['status']=='OK' and any(e['event']=='clue' for e in r['events']));ck('unknown',req({'goal':['reach','a','z']})[1]['status']=='UNKNOWN')
    with urllib.request.urlopen(url+'/matrix',timeout=10) as f:roots=json.load(f)['roots'];ck('matrix',len(roots)==64 and sum(roots)==8)
    if '--browser' in sys.argv:
        from playwright.sync_api import sync_playwright,expect
        with sync_playwright() as pw:
            b=pw.chromium.launch(headless=True,channel='msedge' if os.name=='nt' else 'chrome');page=b.new_page(viewport={'width':1280,'height':820});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            try:
                nav=page.goto(url,timeout=10000);expect(page.locator('#matrix span')).to_have_count(64,timeout=15000);ck('live_matrix',True);ck('csp',"'unsafe-eval'" not in nav.headers.get('content-security-policy',''));page.locator('#run').click();expect(page.locator('#status')).to_have_text(re.compile(r'^OK'),timeout=15000);expect(page.locator('#result')).to_contain_text('180');expect(page.locator('#events')).to_contain_text('spark');ck('live_native_math',True)
                page.locator('#route').select_option('tree');page.locator('#goal').fill('["reach","a","c"]');page.locator('#run').click();expect(page.locator('#events')).to_contain_text('clue',timeout=15000);ck('live_rcn',True);page.set_viewport_size({'width':393,'height':851});expect(page.locator('#run')).to_be_visible();ck('live_mobile',True);ck('no_page_errors',not errors);browser='PASS'
            finally:b.close()
finally:
    p.terminate();p.wait(timeout=10);p.stdout.close()
print('BCE_READER_RESULTS',json.dumps({'checks':checks,'total':len(checks),'browser':browser}),flush=True)

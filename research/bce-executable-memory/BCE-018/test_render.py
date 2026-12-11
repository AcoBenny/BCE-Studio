"""Offline rendering of real local Store responses; not live HTTP/browser qualification."""
from pathlib import Path
import json, tempfile
from evolution import Store
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent

def main():
    n=0
    def ck(ok,name):
        nonlocal n
        if not ok:raise AssertionError(name)
        n+=1;print('PASS',name,flush=True)
    with tempfile.TemporaryDirectory() as td, Store(Path(td),None) as s:
        d={'source':'User-owned application QA data','facts':[['edge','a','b'],['edge','b','c'],['voltage','x','12'],['resistance','x','3']], 'rules':['reach-direct','reach-recursive','ohm-current','electrical-power']}
        rid=s.commit(d,s.preview(d)['digest']);nav={};inspect={}
        for p in ([],[0],[0,0],[0,0,0],[0,0,0,0],[0,0,0,0,0],[1]):nav['/'.join(map(str,p))]=s.navigate(p,[])
        for c in s.state()['cells']:inspect[c['id']]=s.inspect_cell(c['id'],rid)
        obs={'nav':nav,'inspect':inspect,'history':s.history()}
    html=(HERE/'evolution.html').read_text();css=(HERE.parent/'BCE-017'/'studio.css').read_text();js=(HERE/'evolution.js').read_text()
    html=html.replace('<link rel="stylesheet" href="/studio.css">','<style>'+css+'</style>').replace('<script src="/evolution.js" defer></script>','')
    # Replace transport in the test only with already-recorded Store results.
    start=js.index('async function api(');end=js.index('\nfunction panel(',start)
    js=js[:start]+"async function api(url,data){const o=window.recorded;if(url==='/navigate')return o.nav[data.path.join('/')];if(url==='/inspect-cell')return o.inspect[data.id];if(url==='/history')return o.history;throw Error('offline test transport only')}"+js[end:]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':720});errs=[];requests=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content(html);page.evaluate('(o)=>window.recorded=o',obs);page.add_script_tag(content=js);page.locator('#quadrants button').first.wait_for()
        ck(page.locator('#quadrants button').count()==64,'64 real root counters');ck(page.locator('#matches .cell').count()==8,'8 recorded cells');page.screenshot(path=str(HERE/'evolution.png'))
        for level in range(1,6):
            page.locator('#quadrants button').first.click();page.wait_for_function('(d)=>document.getElementById("path").textContent.endsWith(Array(d).fill(0).join("/"))',arg=level);ck(page.locator('#quadrants button').count()==(4 if level<5 else 0),'depth '+str(level))
        page.locator('#matches button').first.click();page.locator('#reader:visible').wait_for();ck('"links_are_proof": false' in page.locator('#detail').inner_text(),'structural link qualification');page.locator('[data-panel=revisions]').click();page.locator('#history .cell').first.wait_for();ck(page.locator('#history .cell').count()==2,'revision display');ck(page.locator('#restore').is_disabled(),'restore confirmation disabled initially')
        page.set_viewport_size({'width':393,'height':851})
        for panel in ['galaxy','reader','revisions']:
            page.locator('[data-panel='+panel+']').click();ck(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'mobile '+panel)
        ck(not errs,'no JS component errors');ck(not requests,'no network requests in offline rendering');browser.close()
    print('TOTAL',n,flush=True)
if __name__=='__main__':main()

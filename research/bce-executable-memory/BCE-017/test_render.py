"""Offline component rendering of recorded local API observations, not live browser integration."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
    root=Path(__file__).parent
    html=(root/'studio.html').read_text();css=(root/'studio.css').read_text();js=(root/'studio.js').read_text();obs=json.loads((root/'offline_observations.json').read_text())
    html=html.replace('<link rel="stylesheet" href="/studio.css">','<style>'+css+'</style>').replace('<script src="/studio.js" defer></script>','')
    # Explicit offline component-only harness: do not invoke live HTTP initialization.
    bootstrap="guard(async()=>{await load();show('Conectat la memoria locală.')});"
    assert js.count(bootstrap)==1
    n=0
    def ck(ok,name):
        nonlocal n
        if not ok:raise AssertionError(name)
        n+=1;print('PASS',name,flush=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':720});errs=[];requests=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content(html);page.add_script_tag(content=js.replace(bootstrap,''));page.evaluate('''o=>{state=o.state;renderKnowledge();renderGalaxy();$('engine').textContent=state.engine;$('runtime').textContent=state.engine;$('active').textContent=`${state.active} / ${state.capacity}`;$('revision').textContent=state.revision.slice(0,8);show('OFFLINE QA · redare observații HTTP, nu sesiune live');$('result').textContent=pretty(o.query.matches);$('proof').textContent=pretty(o.query.proof);$('events').textContent=pretty(o.query.events);$('query-status').textContent='OK · Dovadă verificată (replay)';$('diagnostics').textContent=pretty(state.last)}''',obs)
        ck(page.locator('#active').inner_text()=='8 / 256','actual recorded count rendered');page.screenshot(path='desktop.png')
        for name in ['galaxy','knowledge','import','playground','lab','brain']:
            page.locator('[data-panel='+name+']').click();ck(page.locator('#'+name).is_visible() and page.locator('.panel:visible').count()==1,'navigation '+name)
            if name in ('galaxy','playground'):page.screenshot(path=name+'.png')
        page.locator('[data-panel=galaxy]').click();ck(page.locator('#matrix button').count()==64 and page.locator('#matrix button').first.inner_text()=='0:8','actual root map');page.locator('#matrix button').nth(1).click();ck('goală' in page.locator('#root-cells').inner_text(),'empty root navigation');page.locator('#matrix button').first.click();ck(page.locator('#root-cells .cell').count()==8,'root detail');page.locator('[data-panel=knowledge]').click();page.locator('#filter').fill('voltage');ck(0<page.locator('#cells .cell').count()<8,'knowledge search');ck('<literal text>' in page.locator('#cells').inner_text(),'source rendered as literal text');page.locator('[data-panel=import]').click();ck(page.locator('#commit').is_disabled(),'import disabled without preview');page.set_viewport_size({'width':393,'height':851})
        for name in ['brain','galaxy','knowledge','import','playground','lab']:
            page.locator('[data-panel='+name+']').click();ck(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'mobile fit '+name)
        page.locator('[data-panel=brain]').click();page.screenshot(path='mobile.png');ck(not errs,'no JS component errors');ck(not requests,'no network requests in offline replay');browser.close()
    print('TOTAL',n,flush=True)
if __name__=='__main__':main()

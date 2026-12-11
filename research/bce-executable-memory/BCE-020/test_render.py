"""Offline component rendering with actual Store results; not live browser/API qualification."""
import tempfile,json
from pathlib import Path
from imagination import Store
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent

def main():
 checks=0
 def ck(ok,name):
  nonlocal checks
  assert ok,name
  checks+=1;print('PASS',name,flush=True)
 with tempfile.TemporaryDirectory() as td, Store(Path(td),None) as s:
  d={'source':'owned QA','facts':[['voltage','c1','12'],['resistance','c1','3']],'rules':['ohm-current','electrical-power']};rid=s.commit(d,s.preview(d)['digest']);q={'revision':rid,'goal':['power','c1','?v'],'scenarios':[{'name':'tensiune_dubla','steps':[{'old':['voltage','c1','12'],'new':['voltage','c1','24'],'requires':[]}]},{'name':'neschimbat','steps':[]}]};obs={'state':{'revision':rid,'engine':s.engine,'available':True},'result':s.imagine(q)}
 html=(HERE/'imagination.html').read_text();css=(HERE.parent/'BCE-017'/'studio.css').read_text();js=(HERE/'imagination.js').read_text();html=html.replace('<link rel="stylesheet" href="/studio.css">','<style>'+css+'</style>').replace('<script src="/imagination.js" defer></script>','')
 start=js.index('async function api(');end=js.index('\nfunction clear(',start);js=js[:start]+"async function api(url,data){const o=window.recorded;if(url==='/imagination-state')return o.state;if(url==='/imagine')return o.result;throw Error('offline test transport only')}"+js[end:]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':720});errs=[];requests=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content(html);page.evaluate('(o)=>window.recorded=o',obs);page.add_script_tag(content=js);page.locator('#run').wait_for();page.wait_for_function('!document.getElementById("run").disabled')
  ck('READY' in page.locator('#notice').inner_text(),'revision ready');page.locator('#run').click();page.locator('#results button').first.wait_for();ck(page.locator('#results button').count()==2,'two alternatives');ck('144' in page.locator('#results button').first.inner_text(),'delta');ck('48' in page.locator('#base').inner_text(),'base');ck('intacta' in page.locator('#notice').inner_text(),'base isolation notice');page.locator('#results button').first.click();ck('hypothesis' in page.locator('#detail').inner_text(),'hypothetical proof');ck('original' in page.locator('#detail').inner_text(),'original proof');ck('192' in page.locator('#detail').inner_text(),'actual result');page.screenshot(path=str(HERE/'imagination.png'),full_page=True);page.set_viewport_size({'width':393,'height':851});ck(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'mobile fit');page.locator('#refresh').click();page.wait_for_function('document.querySelectorAll("#results button").length===0');ck(page.locator('#results button').count()==0,'refresh clears stale results');ck(not errs,'no JS component errors');ck(not requests,'no network requests');browser.close()
 print('TOTAL',checks,flush=True)
if __name__=='__main__':main()

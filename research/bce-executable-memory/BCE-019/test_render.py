"""Offline component rendering with actual Store results; not live browser/API qualification."""
import tempfile,json
from pathlib import Path
from cognition import Store
from playwright.sync_api import sync_playwright
HERE=Path(__file__).resolve().parent

def main():
 checks=0
 def ck(ok,name):
  nonlocal checks
  assert ok,name
  checks+=1;print('PASS',name,flush=True)
 with tempfile.TemporaryDirectory() as td, Store(Path(td),None) as s:
  d={'source':'owned QA','facts':[['voltage','c1','12'],['resistance','c1','3']]+[['edge',f'n{i}','end'] for i in range(28)],'rules':['ohm-current','electrical-power']};s.commit(d,s.preview(d)['digest'])
  d={'source':'owned QA','facts':[['edge','extra','end']]};rid=s.commit(d,s.preview(d)['digest']);p=s.page([],[],None,0,32);q=s.page([],[],rid,p['next'],32);cs=s.clues(rid,'power');x=s.execute(rid,cs['candidates'][0]['id'],['power','c1','?v']);obs={'p':p,'q':q,'clues':cs,'execute':x,'detail':s.inspect_cell(p['cells'][0]['id'],rid)}
 html=(HERE/'cognition.html').read_text();css=(HERE.parent/'BCE-017'/'studio.css').read_text();js=(HERE/'cognition.js').read_text();html=html.replace('<link rel="stylesheet" href="/studio.css">','<style>'+css+'</style>').replace('<script src="/cognition.js" defer></script>','')
 start=js.index('async function api(');end=js.index('\nfunction panel(',start);js=js[:start]+"async function api(url,data){const o=window.recorded;if(url==='/page')return data.after?o.q:o.p;if(url==='/clues')return o.clues;if(url==='/execute')return o.execute;if(url==='/inspect-cell')return o.detail;throw Error('offline test transport only')}"+js[end:]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':720});errs=[];requests=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content(html);page.evaluate('(o)=>window.recorded=o',obs);page.add_script_tag(content=js);page.locator('#matches button').first.wait_for()
  ck(page.locator('#matches button').count()==32,'page 1');ck(page.locator('#quadrants button').count()==64,'64 roots');ck(page.locator('#prev').is_disabled(),'previous disabled');page.locator('#next').click();page.wait_for_function('document.querySelectorAll("#matches button").length===1');ck(page.locator('#next').is_disabled(),'page 2 last');page.locator('#prev').click();page.wait_for_function('document.querySelectorAll("#matches button").length===32');ck(page.locator('#prev').is_disabled(),'back to page 1')
  page.locator('#matches button').first.click();page.wait_for_function('document.getElementById("detail").textContent.includes("links_are_proof")');ck('false' in page.locator('#detail').inner_text(),'CRI source')
  page.locator('[data-panel=compose]').click();page.locator('#find').click();page.locator('#candidates button').first.wait_for();ck(page.locator('#execute').is_disabled(),'explicit candidate required');page.locator('#candidates button').first.click();ck(page.locator('#execute').is_enabled(),'candidate selected');page.locator('#execute').click();page.wait_for_function('document.getElementById("proof").textContent.includes("verified")');ck('"verified": true' in page.locator('#proof').text_content(),'actual recorded proof');page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(HERE/'cognition.png'))
  page.set_viewport_size({'width':393,'height':851})
  for panel in ['memory','compose']:
   page.locator('[data-panel='+panel+']').click();ck(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'mobile '+panel)
  ck(not errs,'no JS component errors');ck(not requests,'no network requests');browser.close()
 print('TOTAL',checks,flush=True)
if __name__=='__main__':main()

"""Actual HTTP requests and Chromium live when allowed; replay fallback declared."""
import subprocess,sys,json,urllib.request,urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).parent
p=subprocess.Popen([sys.executable,str(root/'serve.py'),'--port','0'],stdout=subprocess.PIPE,text=True)
checks=[];live=False;block=None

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
    check('mode_rejected',request({'goal':['adult','a'],'mode':'eval'})[0]==400)
    goal=['great','x','w'];first=request({'goal':goal})[1];check('api_ok',first['run']['status']=='OK' and any(x['event']=='spark' for x in first['run']['events']));check('demand_trace',any(x['event']=='demand_plan' for x in first['run']['events']))
    cached=request({'goal':goal})[1];check('cache_trace',cached['run']['cache_hit'] and cached['run']['events'][0]['event']=='proof_cache_hit' and len(cached['run']['events'])==1);check('same_proof',cached['run']['proof']==first['run']['proof'])
    hdc=request({'goal':['parent','x','?y'],'mode':'hdc'})[1];check('hdc_candidates',hdc['run']['status']=='CANDIDATES' and hdc['run']['suggestions'] and not hdc['run']['proof'] and not hdc['run']['matches']);check('hdc_non_authoritative',all(x['authoritative'] is False for x in hdc['run']['events']))
    context=request({'goal':['context','c1'],'mode':'context'})[1];check('context_reader',context['run']['status']=='CANDIDATES' and all('entity' in x for x in context['run']['suggestions']) and not context['run']['proof'])
    jac=request({'goal':['parent','x','?y'],'mode':'jaccard'})[1];check('baseline_reader',jac['run']['status']=='CANDIDATES' and jac['run']['route']=='jaccard')
    tree=request({'goal':goal,'mode':'tree'})[1];check('tree_trace',any(x['event']=='clue' for x in tree['run']['events']) and not tree['run']['cache_hit'])
    calc=request({'goal':['power','c1','?p']})[1];check('api_arithmetic',calc['run']['status']=='OK' and calc['run']['matches']==[['power','c1','180']])
    unknown=request({'goal':['adult','a']})[1];check('api_unknown',unknown['run']['status']=='UNKNOWN')
    graph=request({'goal':['reach','a','?v']})[1];check('bfs_route',graph['run']['solver']=='indexed_bfs' and any(x['event']=='solver_dispatch' for x in graph['run']['events']))
    sub=request({'goal':['reach','a','d']})[1];check('subsumption_route',sub['run']['solver']=='table_subsumption' and sub['run']['cache_hit'] and sub['run']['events'][0]['event']=='subsumed_proof_hit');check('subsumption_result',sub['run']['matches']==[['reach','a','d']] and bool(sub['run']['proof']))
    for name,pkt in [('graph_reader',graph),('subsumed_reader',sub)]:
        (root/(name+'.json')).write_text(json.dumps(pkt,indent=2)+'\n')
    for name,pkt in [('cold_reader',first),('cached_reader',cached),('association_reader',hdc)]:
        (root/(name+'.json')).write_text(json.dumps(pkt,indent=2)+'\n')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1280,'height':820});errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
        try:
            page.goto(url,timeout=4000);page.wait_for_function("document.getElementById('mode').textContent.startsWith('LIVE')",timeout=4000);live=True
        except Exception as exc:
            block=str(exc);(root/'reader_live_blocked.log').write_text(block+'\n');page.close();page=browser.new_page(viewport={'width':1280,'height':820});page.on('pageerror',lambda e:errs.append(str(e)));page.set_content((root/'reader.html').read_text())
        def load(pkt):
            page.locator('#file').set_input_files({'name':'packet.json','mimeType':'application/json','buffer':json.dumps(pkt).encode()});page.wait_for_function("document.getElementById('status').textContent.startsWith("+json.dumps(pkt['run']['status'])+")")
        if live:
            page.locator('#goal').fill(json.dumps(goal));page.locator('#route').select_option('auto');page.locator('#run').click();page.wait_for_function("document.getElementById('metrics').textContent.includes('DOVADĂ REUTILIZATĂ')");check('live_query_cache',True)
            page.locator('#route').select_option('hdc');page.locator('#run').click();page.wait_for_function("document.getElementById('status').textContent.startsWith('CANDIDATES')");check('live_association',True)
        else:check('replay_only',page.locator('#run').is_disabled())
        load(first);check('desktop_width',page.evaluate('document.documentElement.scrollWidth <= innerWidth'));page.locator('#root').click();page.locator('#matrix button:not([disabled])').first.click();check('zoom',page.locator('#path').inner_text()!='Root')
        page.locator('#evidence button').first.click();check('hdc_hex_inspection','hdc_hex' in page.locator('#detail').inner_text());check('proof_readable','Dovadă:' in page.locator('#evidence').inner_text())
        load(graph);check('bfs_rendered','indexed_bfs' in page.locator('#metrics').inner_text());page.screenshot(path=str(root/'desktop_009.png'),full_page=True);load(sub);check('subsumption_rendered','table_subsumption' in page.locator('#metrics').inner_text() and 'subsumed_proof_hit' in page.locator('#event').inner_text());check('subsumption_no_fake_sparks','spark' not in page.locator('#events').inner_text())
        load(cached);check('cache_rendered','DOVADĂ REUTILIZATĂ' in page.locator('#metrics').inner_text() and 'proof_cache_hit' in page.locator('#event').inner_text());check('no_fake_sparks','spark' not in page.locator('#events').inner_text())
        load(hdc);check('candidate_rendered','nu dovadă' in page.locator('#evidence').inner_text());check('candidate_no_proof','Dovadă:' not in page.locator('#evidence').inner_text())
        page.locator('#evidence button').first.click();check('candidate_inspected','hdc_hex' in page.locator('#detail').inner_text());page.set_viewport_size({'width':393,'height':851});check('mobile_width',page.evaluate('document.documentElement.scrollWidth <= innerWidth'));page.screenshot(path=str(root/'mobile_009.png'),full_page=True)
        load(unknown);check('unknown_rendered',page.locator('#status').inner_text().startswith('UNKNOWN'));check('no_browser_errors',not errs);browser.close()
finally:
    p.terminate();p.wait(timeout=10)
print(json.dumps({'checks':checks,'total':len(checks),'browser_mode':'live' if live else 'actual replay + separate live API','live_browser':live,'live_blocker':block},indent=2))

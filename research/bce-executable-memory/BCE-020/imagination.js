'use strict';
const $=id=>document.getElementById(id),token=document.querySelector('meta[name=bce-session]').content;
let revision=null,busy=false;
const pretty=x=>JSON.stringify(x,null,2);
function note(x){$('notice').textContent=x}
async function api(url,data){const options={cache:'no-store',headers:{'X-BCE-Session':token}};if(data!==undefined){options.method='POST';options.headers['Content-Type']='application/json';options.body=JSON.stringify(data)}const res=await fetch(url,options),obj=await res.json();if(!res.ok)throw Error(obj.error||`HTTP ${res.status}`);return obj}
function clear(){$('base').textContent='Nicio executie.';$('results').replaceChildren();$('detail').textContent='Alege un rezultat.'}
async function refresh(){revision=null;clear();$('run').disabled=true;const r=await api('/imagination-state');revision=r.revision;$('run').disabled=!r.available;note(`${r.engine} · revizia ${revision.slice(0,12)} · ${r.available?'READY':'HOLD: native necalificat'}`)}
async function run(){clear();const r=await api('/imagine',{revision,goal:JSON.parse($('goal').value),scenarios:JSON.parse($('scenarios').value)});$('base').textContent=pretty({status:r.base.status,matches:r.base.matches,verified:r.base.verified});for(const s of r.scenarios){const row=document.createElement('div'),b=document.createElement('button');row.className='cell';b.textContent=`${s.name} · ${s.result.status} · ${s.result.verified?'verificat conditional':'neconfirmat'} · delta ${s.comparison.delta??'—'}`;b.addEventListener('click',()=>{$('detail').textContent=pretty(s)});row.append(b);$('results').append(row)}note(`${r.scenarios.length} alternative · memorie de baza ${r.base_unchanged?'intacta':'neconfirmata'} · rezultat ipotetic, nu predictie reala`)}
async function guard(fn){if(busy)return;busy=true;try{await fn()}catch(e){note('HOLD · '+e.message)}finally{busy=false}}
$('refresh').addEventListener('click',()=>guard(refresh));$('run').addEventListener('click',()=>guard(run));guard(refresh);

"use strict";
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name="bce-session"]').content;
let current=null;
function controls(busy){$("import").disabled=busy||!current;$("query").disabled=busy||!current||!current.initialized;$("goal").disabled=busy||!current||!current.initialized||!current.goal_source_sha256;}
async function call(path,body){
  const headers={"X-BCE-Session":token};
  const options={headers,cache:"no-store"};
  if(body!==undefined){options.method="POST";headers["Content-Type"]="application/json";options.body=JSON.stringify(body);}
  const res=await fetch(path,options);
  const out=await res.json();
  if(!res.ok)throw Error(out.error||"Request refused; review namespace and restart if needed.");
  return out;
}
async function refresh(){current=await call("/fcr-state");$("state").textContent=current.status+" · "+current.second_brain.namespace+" · "+(current.initialized?"ready":"import required");}
async function action(op){
  controls(true);
  try{
    const body=op==="import"?{packet:JSON.parse($("packet").value),confirm:true}:op==="goal"?JSON.parse($("goal-packet").value):{seeds:[$("seed").value],fact:$("fact").value,limit:128};
    body.second_brain=current.second_brain;
    $("result").textContent=JSON.stringify(await call("/fcr/"+op,body),null,2);
  }catch(e){$("result").textContent=e.message;}
  try{await refresh();}catch(e){current=null;$("state").textContent=e.message;}
  controls(false);
}
$("import").addEventListener("click",()=>action("import"));
$("query").addEventListener("click",()=>action("query"));
$("goal").addEventListener("click",()=>action("goal"));
refresh().catch(e=>{$("state").textContent=e.message;}).finally(()=>controls(false));

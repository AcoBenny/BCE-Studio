"use strict";
const $=id=>document.getElementById(id);
let token=location.hash.slice(1);
try{
  if(token)sessionStorage.setItem("bce-ann-session",token);
  else token=sessionStorage.getItem("bce-ann-session")||"";
}catch(e){}
if(location.hash)history.replaceState(null,"",location.pathname);
let seen=null,active=false,configured=false,closed=false,sending=false,polling=false,epoch=0;
let historyMessages=[],pendingTurn=null,partialBubble=null;
async function api(path,body){
  const opts={headers:{Authorization:"Bearer "+token}};
  if(body!==undefined){opts.method="POST";opts.headers["Content-Type"]="application/json";opts.body=JSON.stringify(body);}
  const res=await fetch(path,opts);
  return await res.json();
}
function notice(text){$("notice").textContent=text||"";}
function bubble(author,text,kind){
  const node=document.createElement("div");node.className="bubble "+kind;
  const label=document.createElement("strong");label.textContent=author;
  node.append(label,document.createTextNode(text));$("transcript").append(node);
  $("transcript").scrollTop=$("transcript").scrollHeight;
  return node;
}
function metric(label,value){
  const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=label;dd.textContent=value;
  $("resources").append(dt,dd);
}
function display(s){
  if(!s.roles){notice(s.status);return;}
  configured=s.status==="CONFIGURED_NOT_ADMITTED"||s.status==="BUSY";
  active=s.active;
  $("status").textContent=s.status;
  $("roles").replaceChildren();
  for(const [role,info] of Object.entries(s.roles)){
    const el=document.createElement("span");el.textContent=role+" · "+(info.name||"indisponibil")+(info.name?" (neadmis)":"")+(info.duplicate_path?" · cale duplicată":"");$("roles").append(el);
  }
  $("send").disabled=active||!configured||sending;$("clear").disabled=active||sending;$("stop").disabled=!active;
  $("config").querySelectorAll("input,button").forEach(el=>el.disabled=active||s.status==="HOLD_RELEASE_UNCONFIRMED");
  const t=s.task||{};
  $("route").textContent=t.role?t.role+" · "+(t.selection||""): "Nicio rută activă";
  $("resources").replaceChildren();
  metric("GPU",s.gpu||"—");
  metric("Configurare",s.settings||"—");
  metric("RAM proces",t.memory?.private_bytes!=null?Math.round(t.memory.private_bytes/1048576)+" MiB":"—");
  metric("VRAM","—");
  metric("Încărcare",t.load_ms!=null?t.load_ms+" ms":"—");
  metric("Tokeni/s",t.tokens_per_second??"—");
  metric("Policy Memory",t.policy?.status||"—");
  metric("Observații",t.observation_export||"—");
  metric("Istoric același scope",t.policy?.history?.count??"—");
  metric("Mediană istorică tokeni/s",t.policy?.history?.median_tokens_per_second??"—");
  metric("Eliberare",t.release||"—");
  $("route-info").textContent=JSON.stringify({role:t.role||null,selection:t.selection||null,map:t.model_map||null,policy:t.policy||null,resource_scope:t.resource_scope||null},null,2);
  if(t.id&&t.status==="EXECUTION_PENDING"&&t.stream_text){
    if(!partialBubble)partialBubble=bubble("BCE · text parțial",t.stream_text,"assistant partial");
    else partialBubble.lastChild.textContent=t.stream_text;
  }
  if(t.id&&t.status!=="EXECUTION_PENDING"&&seen!==t.id){
    seen=t.id;
    if(partialBubble){partialBubble.remove();partialBubble=null;}
    if(t.completion&&t.status==="PILOT_COMPLETION_RELEASE_PASS"){
      bubble("BCE · "+t.role,t.completion.response,"assistant");
      if(pendingTurn?.id===t.id&&pendingTurn.context){
        historyMessages.push({role:"user",content:pendingTurn.prompt},{role:"assistant",content:t.completion.response});
      }
    }else notice(t.reason||t.status);
    pendingTurn=null;
  }
}
async function refresh(){if(closed||sending||polling)return;polling=true;const version=epoch;try{const s=await api("/api/status");if(!sending&&version===epoch)display(s);}catch(e){notice("Server local indisponibil");}finally{polling=false;}}
$("config").addEventListener("submit",async e=>{
  e.preventDefault();notice("");
  const models={};for(const r of ["Rapid","Mediu","Complex"]){if($(r).value.trim())models[r]=$(r).value.trim();}
  try{const r=await api("/api/config",{archive:$("archive").value.trim(),work_dir:$("work").value.trim(),models,policy_dir:$("policy").value.trim()});if(r.roles)display(r);else notice(r.status);}catch(e){notice("Configurare nereușită");}
});
$("mode").addEventListener("change",()=>{$("role").disabled=$("mode").value!=="manual";$("allow").hidden=$("mode").value!=="hybrid";});
$("message").addEventListener("submit",async e=>{
  e.preventDefault();if(active||sending)return;notice("");$("send").disabled=true;sending=true;epoch++;
  const prompt=$("prompt").value;const mode=$("mode").value;
  const context=$("chat-mode").value==="context";
  const body={mode,max_tokens:Number($("max").value),device:"CPU",authorize:true,stream:$("stream").checked};
  if(context)body.messages=[...historyMessages,{role:"user",content:prompt}];else body.prompt=prompt;
  if(mode==="manual")body.role=$("role").value;
  if(mode==="hybrid")body.allowed=[...$("allow").querySelectorAll("input:checked")].map(x=>x.value);
  try{const t=await api("/api/generate",body);if(t.id){pendingTurn={id:t.id,prompt,context};bubble("Tu",prompt,"user");$("prompt").value="";}else notice(t.status);}catch(e){notice("Cerere nereușită; fără retry");}finally{sending=false;}await refresh();
});
$("stop").onclick=async()=>{try{const r=await api("/api/stop",{});notice(r.status);}catch(e){notice("Oprire neconfirmată");}};
$("clear").onclick=()=>{if(active||sending)return;historyMessages=[];pendingTurn=null;$("transcript").replaceChildren();notice("Conversație nouă; contextul anterior nu va fi transmis.");};
$("shutdown").onclick=async()=>{try{await api("/api/shutdown",{});closed=true;try{sessionStorage.removeItem("bce-ann-session");}catch(e){}$("status").textContent="Închidere solicitată · eliberarea este verificată de proces";$("send").disabled=true;$("stop").disabled=true;}catch(e){notice("Închidere neconfirmată");}};
$("send").disabled=true;
if(!token){notice("Deschide aplicația prin launcher pentru o sesiune autorizată.");}else{
  api("/api/config").then(r=>{
    if(r.config){
      $("archive").value=r.config.archive;$("work").value=r.config.work_dir;
      $("policy").value=r.config.policy_dir;
      for(const role of ["Rapid","Mediu","Complex"])$(role).value=r.config.models[role]||"";
    }
    if(r.status&&r.status.startsWith("HOLD"))notice(r.status+" · configurează din nou fișierele.");
  }).catch(()=>notice("Restaurarea configurației nu a reușit"));
  refresh();setInterval(refresh,250);
}

let candidates=[];
$("discovery").addEventListener("submit",async e=>{
  e.preventDefault();const root=$("scan-root").value.trim();const select=$("candidate");
  $("pick").disabled=true;candidates=[];select.replaceChildren();
  try{
    const r=await api("/api/discover",{root});
    if(!r.candidates){notice(r.status);return;}
    candidates=r.candidates;
    for(const [i,c] of candidates.entries()){
      const option=document.createElement("option");option.value=String(i);
      option.textContent=c.name+" · "+Math.round(c.bytes/1048576)+" MiB · "+c.kind;
      select.append(option);
    }
    $("pick").disabled=!candidates.length;
    if(!$("work").value)$("work").value=root;
    notice(r.status+" · "+candidates.length+" fișiere; compatibilitatea nu este verificată.");
  }catch(e){notice("Scanarea locală nu a reușit");}
});
$("pick").onclick=()=>{
  const c=candidates[Number($("candidate").value)],target=$("assign").value;
  if(!c||((target==="archive")?c.kind!=="PINNED_ARCHIVE_CANDIDATE":c.kind!=="GGUF")){
    notice("Alege un fișier compatibil cu tipul câmpului; runtime alternativ HOLD.");return;
  }
  $(target).value=c.path;notice("Fișier selectat, nevalidat.");
};
$("host").onclick=async()=>{
  try{
    const r=await api("/api/hardware",{root:$("scan-root").value.trim()});
    const mib=v=>Number.isFinite(v)?Math.round(v/1048576)+" MiB":"necunoscut";
    $("host-info").textContent=r.ram?("RAM disponibil: "+mib(r.ram.available_bytes)+" / "+mib(r.ram.total_bytes)+
     " · SSD/HDD: "+r.storage.medium+" · "+(r.gpu.map(g=>String(g.name||"GPU")+": "+mib(g.vram_free)+" liber").join("; ")||"GPU: necunoscut")+" · Admitere GPU HOLD"):r.status;
  }catch(e){notice("Detectarea hardware nu a reușit");}
};

for(const button of document.querySelectorAll("[data-view]"))button.onclick=()=>{
  for(const item of document.querySelectorAll("[data-view]"))item.setAttribute("aria-pressed",String(item===button));
  for(const view of document.querySelectorAll(".view"))view.hidden=view.id!=="view-"+button.dataset.view;
};
$("inspect-map").onclick=async()=>{
  $("inspect-map").disabled=true;
  try{const r=await api("/api/map",{role:$("map-role").value});$("map-info").textContent=JSON.stringify(r,null,2);}
  catch(e){notice("Harta indisponibilă");}finally{$("inspect-map").disabled=false;}
};
$("verify-provider").onclick=async()=>{
  $("verify-provider").disabled=true;
  try{const r=await api("/api/provider");$("provider-info").textContent=JSON.stringify(r,null,2);}
  catch(e){notice("Verificarea runtime-ului nu a reușit");}finally{$("verify-provider").disabled=false;}
};

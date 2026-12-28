"use strict";
const $=id=>document.getElementById(id);
let token=location.hash.slice(1);
try{
  if(token)sessionStorage.setItem("bce-ann-session",token);
  else token=sessionStorage.getItem("bce-ann-session")||"";
}catch(e){}
if(location.hash)history.replaceState(null,"",location.pathname);
let seen=null,active=false,configured=false,closed=false,sending=false,polling=false,epoch=0;
let rolesSignature="";
let historyMessages=[],pendingTurn=null,partialBubble=null;
async function api(path,body){
  const opts={headers:{Authorization:"Bearer "+token}};
  if(body!==undefined){opts.method="POST";opts.headers["Content-Type"]="application/json";opts.body=JSON.stringify(body);}
  const res=await fetch(path,opts);
  return await res.json();
}
function notice(text){$("notice").textContent=text||"";}
function bubble(author,text,kind){
  $("chat-hint")?.remove();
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
  const hint=$("chat-hint");if(hint)hint.textContent=configured?"Model configurat. Scrie un mesaj; admiterea se verifică înainte de inferență.":"Configurează un model în secțiunea Modele.";

  $("status").textContent=s.status;
  $("roles").replaceChildren();
  for(const [role,info] of Object.entries(s.roles)){
    const el=document.createElement("span");el.textContent=role+" · "+(info.name||"indisponibil")+(info.name?" (admitere la cerere)":"")+(info.duplicate_path?" · cale duplicată":"");$("roles").append(el);
  }
  const available=Object.keys(s.roles).filter(r=>s.roles[r].name);
  const sig=available.join(",");
  if(sig!==rolesSignature){
    rolesSignature=sig;
    for(const id of ["role","map-role"]){
      const sel=$(id),previous=sel.value;
      for(const opt of sel.options)opt.disabled=!available.includes(opt.value);
      if(!available.includes(previous)&&available.length)sel.value=available[0];
    }
    for(const cb of $("allow").querySelectorAll("input")){cb.disabled=!available.includes(cb.value);if(cb.disabled)cb.checked=false;}
  }
  $("send").disabled=active||!configured||sending;$("clear").disabled=active||sending;$("stop").disabled=!active&&!s.resident;
  $("config").querySelectorAll("input,button").forEach(el=>el.disabled=active||s.status==="HOLD_RELEASE_UNCONFIRMED");
  const t=s.task||{};
  $("diagnose").disabled=active||sending||!configured;
  if(t.diagnostic){
    const lines=[t.status+" · "+t.role+" · "+(t.device||"")+" "+(t.load_kind||"")+" "+t.phase];
    const size=v=>Number.isFinite(v)?(v/1048576).toFixed(1)+" MiB":"—";
    for(const run of t.report?.runs||[]){
      lines.push(run.device+" · "+run.release+" "+(run.hold||""));
      for(const row of run.turns)lines.push(row.kind+" · TTFT "+(row.ttft_ms??"—")+" ms · "+row.tokens_per_second+" t/s · "+row.backend_layers+" straturi GPU"+
        "\nRAM privată "+size(row.job_bytes.private_bytes)+" · VRAM liberă "+size(row.vram_free_observed_bytes)+" · KV estimat "+size(row.estimated_kv_bytes));
    }
    if(t.report_path)lines.push(t.report_path);
    $("comparison").textContent=lines.join("\n");
    if(t.status!=="EXECUTION_PENDING")seen=t.id;
  }
  $("route").textContent=t.role?t.role+" · "+(t.device||"CPU")+" · "+(t.selection||""): "Nicio rută activă";
  const phases={VERIFYING:"Verificare fișier și motor",ADMISSION:"Identitate și buget RAM/commit",LOADING:"Încărcare model",TOKENIZING:"Pregătire și tokenizare",GENERATING:"Generare",RELEASING:"Eliberare resurse",FINISHED:"Finalizat",HOLD:"Oprit înainte de confirmare"};
  $("live-activity").hidden=!t.id;
  const running=active&&t.status==="EXECUTION_PENDING";
  $("live-pulse").classList.toggle("running",running);
  $("chat-progress").textContent=t.phase?(phases[t.phase]||t.phase)+" · context "+(t.context_tokens||"AUTO")+" · max "+(t.max_tokens||"—")+" tokeni":"";
  const sec=v=>Number.isFinite(v)?(v/1000).toFixed(1)+" s":"—";
  $("live-time").textContent=t.id?sec(t.elapsed_ms):"";
  const a=t.activity||{},tele=t.telemetry||{};
  const step={ENGINE_ARCHIVE:"Verificare/extragere motor",MODEL_SHA256:"SHA256 model",ENGINE_SHA256:"SHA256 executabil",HOST_IDENTITY:"Identificare host și volume",BEFORE_PROCESS:"Reverificare înainte de creare proces",BEFORE_RESUME:"Reverificare înainte de pornire",VERIFYING_RESULT:"Verificare integritate după generare"};
  const measurable=running&&Number.isFinite(a.bytes_done)&&Number.isFinite(a.bytes_total)&&a.bytes_total>0&&a.bytes_done>=0&&a.bytes_done<=a.bytes_total;
  $("hash-progress").hidden=!measurable;
  if(measurable){$("hash-progress").max=a.bytes_total;$("hash-progress").value=a.bytes_done;}
  const bytes=v=>Number.isFinite(v)?Math.round(v/1048576)+" MiB":"—";
  const details=[step[a.step]||"",measurable?bytes(a.bytes_done)+" / "+bytes(a.bytes_total):"",running&&t.stream_chunks?String(t.stream_chunks)+" fragmente text primite (nu tokeni)":"",running&&t.activity_age_ms>20000?"Niciun progres măsurabil nou de "+sec(t.activity_age_ms)+"; operația poate fi încă în curs. Poți solicita oprirea.":""].filter(Boolean);
  $("live-detail").textContent=details.join(" · ");
  $("live-cpu").textContent=running&&Number.isFinite(tele.cpu_percent)?tele.cpu_percent+"%":"—";
  $("live-ram").textContent=running?bytes(tele.ram_available):"—";
  $("live-process").textContent=running&&t.live_process?bytes(t.live_process.working_set_bytes):"—";
  $("live-vram").textContent=t.gpu_os?.length?t.gpu_os.map(g=>bytes(g.vram_free)+" liber").join(" / "):"—";
  $("reasoning-text").textContent=t.completion?.reasoning_summary||"Motorul nu a furnizat un rezumat separat. Etapele de mai sus sunt activitate reală, nu raționament simulat.";
  $("resources").replaceChildren();
  const budget=t.diagnostics?.budget;
  const mib=v=>Number.isFinite(v)?Math.round(v/1048576)+" MiB":"—";
  if(t.diagnostics){metric("Identitate CPU",t.diagnostics.model_identity?.cpu?"verificată":"neconfirmată");metric("Volum model",t.diagnostics.model_identity?.volume?"verificat":"neconfirmat");metric("Volum lucru",t.diagnostics.work_identity?.volume?"verificat":"neconfirmat");metric("Tip mediu model",t.diagnostics.model_medium||"—");}
  if(t.diagnostics?.revalidation){const r=t.diagnostics.revalidation;metric("Reverificare",r.stage+" · "+r.status+(r.reason?" · "+r.reason:""));}
  if(t.diagnostics?.latest_fit){metric("RAM ultima probă",mib(t.diagnostics.latest_fit.ram));metric("Commit ultima probă",mib(t.diagnostics.latest_fit.commit));}
  if(budget){
    metric("Buget la admitere",budget.architecture||"—");
    metric("KV estimat",budget.estimated_kv_bytes==null?"Necunoscut · rezervă Alpha 2.3":mib(budget.estimated_kv_bytes)+" · FP16");
    metric("Rezervă runtime",mib(budget.runtime_reserve_bytes));
    metric("Marjă pornire",mib(budget.startup_cushion_bytes));metric("RAM la admitere",mib(budget.ram_available_bytes));metric("Rezervă RAM",mib(budget.ram_floor_bytes));metric("Cap proces",mib(budget.cap_bytes));metric("Minim trial",mib(budget.minimum_bytes));metric("Commit la admitere",mib(budget.commit_available_bytes));}

  const layout=budget?.layout, proof=t.diagnostics?.offload;
  metric("GPU",proof?.device|| (t.device==="HYBRID"?"Neconfirmat":"—"));
  if(layout){
    metric("Straturi GPU planificate",layout.offloaded+"/"+layout.layers);
    metric("Straturi raportate de motor",proof?.layers??"—");
    metric("VRAM estimată",mib(layout.vram_need));
    metric("KV estimat GPU / CPU",mib(layout.kv_gpu_bytes)+" / "+mib(layout.kv_cpu_bytes));
    metric("Buffer model raportat",proof?proof.model_buffer_mib+" MiB":"—");
  }
  metric("Configurare",s.settings||"—");
  metric("Commit privat măsurat",t.memory?.private_bytes!=null?Math.round(t.memory.private_bytes/1048576)+" MiB":"—");
  metric("VRAM liberă · ultima probă OS",mib(t.diagnostics?.gpu_free_os_bytes));
  if(t.load_kind&&!t.diagnostic)metric("Sesiune",t.load_kind+" · #"+t.turn+" · "+t.turn_ms+" ms total");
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
    if(t.completion&&["PILOT_COMPLETION_RELEASE_PASS","SESSION_COMPLETION_RESIDENT"].includes(t.status)){
      bubble("BCE · "+t.role,t.completion.response,"assistant");
      if(pendingTurn?.id===t.id&&pendingTurn.context){
        historyMessages.push({role:"user",content:pendingTurn.prompt},{role:"assistant",content:t.completion.response});
      }
    }else {
      const reasons={HOLD_CPU_HOST_IDENTITY:"Identitatea CPU/host nu a putut fi confirmată.",HOLD_MODEL_VOLUME_IDENTITY:"Identitatea volumului modelului lipsește.",HOLD_WORK_VOLUME_IDENTITY:"Identitatea volumului de lucru lipsește.",HOLD_COLD_JOB_HEADROOM:"RAM sau commit insuficient după rezerva sistemului. Închide aplicații sau selectează un model/context mai mic.",HOLD_CONTEXT_AUTO_BOUND:"Niciun profil disponibil nu poate cuprinde cererea și ieșirea solicitată. Redu istoricul sau tokenii generați.",HOLD_MODEL_CONTEXT_UNVERIFIED:"Contextul solicitat depășește metadatele verificate. Alege un profil mai mic.",HOLD_PROMPT_TOKEN_BOUND:"Mesajul și istoricul depășesc bugetul de context. Redu istoricul sau mărește profilul dacă resursele permit.",HOLD_RUNTIME_CONTEXT_UNVERIFIED:"Motorul nu a confirmat contextul modelului.",HOLD_MODEL_PROCESS_EXIT:"Motorul s-a închis în timpul încărcării. Compatibilitatea modelului sau capul de memorie pot fi cauza.",HOLD_MODEL_READY_TIMEOUT:"Motorul nu a devenit disponibil în timpul permis."};
      const why=t.reason||t.status;
      const gate=t.diagnostics?.revalidation;
      const reserve=t.diagnostics?.reservation;
      const detail=why==="HOLD_GOVERNOR_REVALIDATION"&&gate?gate.stage+" · "+gate.status+" · "+(gate.reason||"Identitate/contract schimbat"):
        why==="HOLD_GOVERNOR_RESERVATION"&&reserve?JSON.stringify(reserve):"";
      const specific={CAPACITY_OR_RESERVE_RAM:"RAM disponibil a scăzut sub cap și rezerva sistemului.",CAPACITY_OR_RESERVE_COMMIT:"Commit disponibil insuficient.",CAPACITY_OR_RESERVE_STORAGE:"Spațiu de stocare insuficient.",HOLD_VOLUME_CHANGED:"Identitatea volumului s-a schimbat.",HOLD_ACTIVE_BINDING:"Contractul sau rezervarea activă nu mai corespund."};
      const explanation=specific[gate?.reason]||specific[gate?.status]||reasons[why]||why;
      bubble("BCE · HOLD",explanation+" ("+why+")"+(detail?" · "+detail:""),"error");notice(why);
    }
    pendingTurn=null;
  }
}
async function refresh(){if(closed||sending||polling)return;polling=true;const version=epoch;try{const s=await api("/api/status");if(!sending&&version===epoch)display(s);}catch(e){$("live-pulse").classList.remove("running");notice("Server local indisponibil; activitatea nu poate fi confirmată.");}finally{polling=false;}}
$("config").addEventListener("submit",async e=>{
  e.preventDefault();notice("");
  const models={};for(const r of ["Rapid","Mediu","Complex"]){if($(r).value.trim())models[r]=$(r).value.trim();}
  try{const r=await api("/api/config",{archive:$("archive").value.trim(),work_dir:$("work").value.trim(),models,policy_dir:$("policy").value.trim()});if(r.roles){display(r);notice("Modele salvate. Admiterea are loc înainte de inferență.");openView("chat");loadConfig();}else notice(r.status);}catch(e){notice("Configurare nereușită");}
});
$("context-size").addEventListener("change",()=>{const max=Math.min(2048,(Number($("context-size").value)||4096)/2);$("max").max=String(max);if(Number($("max").value)>max)$("max").value=String(max);});
$("mode").addEventListener("change",()=>{$("role").disabled=$("mode").value!=="manual";$("allow").hidden=$("mode").value!=="hybrid";});
$("diagnose").addEventListener("click",async()=>{
  if(active||sending)return;
  $("diagnose").disabled=true;
  try{
    const t=await api("/api/diagnostic",{authorize:true,role:$("role").value,context_tokens:Number($("context-size").value)||256,threads:Number($("threads").value)});
    $("comparison").textContent=t.status;
  }catch(e){notice("Diagnostic indisponibil");}
  refresh();
});
$("message").addEventListener("submit",async e=>{
  e.preventDefault();if(active||sending)return;notice("");$("send").disabled=true;sending=true;epoch++;
  const prompt=$("prompt").value;const mode=$("mode").value;
  const context=$("chat-mode").value==="context";
  const body={mode,context_tokens:Number($("context-size").value),threads:Number($("threads").value),max_tokens:Number($("max").value),device:$("device").value,authorize:true,stream:$("stream").checked};
  if(body.device!=="CPU"&&$("gpu-archive").value.trim())body.gpu_archive=$("gpu-archive").value.trim();
  if($("persistent").checked)body.persistent=true;
  if(context)body.messages=[...historyMessages,{role:"user",content:prompt}];else body.prompt=prompt;
  if(mode==="manual")body.role=$("role").value;
  if(mode==="hybrid")body.allowed=[...$("allow").querySelectorAll("input:checked")].map(x=>x.value);
  try{const t=await api("/api/generate",body);if(t.id){pendingTurn={id:t.id,prompt,context};bubble("Tu",prompt,"user");$("prompt").value="";}else {bubble("BCE · HOLD",t.status,"error");notice(t.status);}}catch(e){notice("Cerere nereușită; fără retry");}finally{sending=false;}await refresh();
});
$("stop").onclick=async()=>{try{const r=await api("/api/stop",{});notice(r.status);}catch(e){notice("Oprire neconfirmată");}};
$("clear").onclick=()=>{if(active||sending)return;historyMessages=[];pendingTurn=null;$("transcript").replaceChildren();notice("Conversație nouă; contextul anterior nu va fi transmis.");};
$("shutdown").onclick=async()=>{try{await api("/api/shutdown",{});closed=true;try{sessionStorage.removeItem("bce-ann-session");}catch(e){}$("status").textContent="Închidere solicitată · eliberarea este verificată de proces";$("send").disabled=true;$("stop").disabled=true;}catch(e){notice("Închidere neconfirmată");}};
$("send").disabled=true;
function openView(name){
  for(const item of document.querySelectorAll("[data-view]"))item.setAttribute("aria-pressed",String(item.dataset.view===name));
  for(const view of document.querySelectorAll(".view"))view.hidden=view.id!=="view-"+name;
}
async function loadConfig(){
  const r=await api("/api/config");
  const cfg=r.config||r.defaults||{};
  $("archive").value=cfg.archive||"";$("work").value=cfg.work_dir||"";$("policy").value=cfg.policy_dir||"";
  for(const role of ["Rapid","Mediu","Complex"])$(role).value=cfg.models?.[role]||"";
  $("runtime-summary").textContent=r.runtime_status==="CPU_ARCHIVE_IDENTITY_MATCH_NOT_ADMITTED"?
    "Motor CPU verificat · admiterea la inferență rămâne separată":
    "Motor CPU indisponibil · "+(r.runtime_status||"HOLD")+" · import avansat pentru recuperare";
  if(!r.config)openView("models");
  $("runtime-summary").textContent+=r.vulkan_status==="VULKAN_VERIFIED"?" · Vulkan inclus și verificat":" · Vulkan neverificat";
  $("gpu-archive").parentElement.hidden=r.vulkan_status==="VULKAN_VERIFIED";
  if(r.status&&r.status.startsWith("HOLD"))notice(r.status+" · configurează din nou fișierele.");
}
if(!token){notice("Deschide aplicația prin launcher pentru o sesiune autorizată.");}else{
  loadConfig().catch(()=>notice("Restaurarea configurației nu a reușit"));
  refresh();setInterval(refresh,250);
}

let candidates=[];
$("discovery").addEventListener("submit",async e=>{
  e.preventDefault();const root=$("scan-root").value.trim();const select=$("candidate");
  $("pick").disabled=true;candidates=[];select.replaceChildren();
  try{
    const r=await api("/api/discover",{root});
    if(!r.candidates){notice(r.status);return;}
    candidates=r.candidates.filter(c=>c.kind==="GGUF");
    for(const [i,c] of candidates.entries()){
      const option=document.createElement("option");option.value=String(i);
      option.textContent=c.name+" · "+Math.round(c.bytes/1048576)+" MiB · "+c.kind;
      select.append(option);
    }
    $("pick").disabled=!candidates.length;
    if(candidates.length===1){$("Rapid").value=candidates[0].path;}
    notice(r.status+" · "+candidates.length+" modele găsite; compatibilitatea nu este verificată.");
  }catch(e){notice("Scanarea locală nu a reușit");}
});
$("pick").onclick=()=>{
  const c=candidates[Number($("candidate").value)],target=$("assign").value;
  if(!c||c.kind!=="GGUF"){
    notice("Alege un fișier compatibil cu tipul câmpului; runtime alternativ HOLD.");return;
  }
  $(target).value=c.path;notice("Model atribuit. Apasă Configurează modelele; admiterea se verifică înainte de inferență.");
};
$("host").onclick=async()=>{
  try{
    const r=await api("/api/hardware",configured?{}:{root:$("scan-root").value.trim()});
    const mib=v=>Number.isFinite(v)?Math.round(v/1048576)+" MiB":"necunoscut";
    $("host-info").textContent=r.ram?("RAM disponibil: "+mib(r.ram.available_bytes)+" / "+mib(r.ram.total_bytes)+
     " · "+(configured?"Stocare lucru: ":"Stocare modele: ")+r.storage.medium+(r.policy_storage?" · Policy: "+r.policy_storage.medium:"")+" · "+(r.gpu.map(g=>String(g.name||"GPU")+": "+mib(g.vram_free)+" liber").join("; ")||"GPU: necunoscut")+" · Admitere GPU HOLD"):r.status;
  }catch(e){notice("Detectarea hardware nu a reușit");}
};

for(const button of document.querySelectorAll("[data-view]"))button.onclick=()=>{
  openView(button.dataset.view);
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

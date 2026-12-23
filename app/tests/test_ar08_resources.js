/* Fake DOM unit: real HTTP contract is covered by test_ar08_resources.py. */
"use strict";
const assert=require("node:assert/strict"), fs=require("node:fs"), vm=require("node:vm"), path=require("node:path");
const elements=new Map(), element=id=>{
  if(!elements.has(id))elements.set(id,{textContent:"",value:"",checked:false,hidden:false});
  return elements.get(id);
};
element("limit").value="3";element("prompt").value="ab";
const document={getElementById:element,querySelector:()=>({content:"token"}),querySelectorAll:()=>[]};
let reply={ok:true,data:{route:"EXACT_NEURAL_REUSE",result:{text:"test"},receipt:{wall_seconds:.1,
  evaluated_count:0,resource_plan:{additional_ram_bytes:1048576,reserve_ram_bytes:2097152,kv_bytes:4096,
    cache_budget_bytes:8192,additional_disk_bytes:0,already_allocated_disk_bytes:0}},
  product_resources:{wall_seconds:.05,cpu_seconds:.02,process_before:{VmRSS:1048576},process_after:{VmRSS:2097152,VmHWM:3145728}}}};
const fetch=async (url,options)=>url==="/converter-state"?{ok:true,json:async()=>({mode:"hybrid",engine:"Hybrid",scope:"EXPERIMENTAL",brain_sha256:"a".repeat(64),profile:"alpha",budget_mib:1})}:{ok:reply.ok,json:async()=>reply.data};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,"../converter.js"),"utf8"),{document,fetch});
(async()=>{
  await new Promise(resolve=>setImmediate(resolve));
  await element("run").onclick();
  const first=element("resources").textContent;
  assert.match(first,/Estimated additional RAM: 1.00 MiB · reserve: 2.00 MiB \(not an RSS cap\)/);
  assert.match(first,/Observed process RAM before → after: 1.00 MiB → 2.00 MiB/);
  assert.match(first,/Observed lifetime peak: 3.00 MiB · private bytes: Unavailable/);
  assert.match(first,/Live evaluated positions: 0 \(exact reuse\)/);
  reply={ok:false,data:{error:"refused",receipt:{reason_code:"LIMIT_EXCEEDED"}}};
  await element("run").onclick();
  const denied=element("resources").textContent;
  assert.match(denied,/Process observations unavailable/);
  assert.match(denied,/Admission \/ result: LIMIT_EXCEEDED/);
  assert.ok(!denied.includes("1.00 MiB"));
  console.log("AR08 resource UI estimate/observed/reuse/refusal PASS (fake DOM)");
})().catch(error=>{console.error(error);process.exitCode=1;});

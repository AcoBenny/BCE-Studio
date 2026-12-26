/* Focused client contract with a fake DOM/HTTP transport, not browser QA. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const code = fs.readFileSync(path.join(__dirname, "../converter.js"), "utf8");

async function scenario(mode) {
  const elements = new Map(), sent = [];
  const element = id => {
    if (!elements.has(id)) elements.set(id,{textContent:"",value:"",checked:false,hidden:false});
    return elements.get(id);
  };
  element("limit").value = "3";
  element("hybrid-help").hidden = true;
  const document = {getElementById:element,querySelector:()=>({content:"local-session"}),
    querySelectorAll:()=>[]};
  const fetch = async (url,options) => {
    assert.equal(options.headers["X-BCE-Session"],"local-session");
    if (url === "/converter-state") return {ok:true,json:async()=>({
      mode, engine:mode, scope:"INSTALLED_EXPERIMENTAL_HOLD_REFERENCE",
      brain_sha256:"a".repeat(64),profile:"alpha",budget_mib:1})};
    if (url === "/converter/activate") {
      assert.deepEqual(JSON.parse(options.body),{confirm:true});
      return {ok:true,json:async()=>({status:"ACTIVATED_EXPERIMENTAL"})};
    }
    assert.equal(url,"/converter/run");
    sent.push(JSON.parse(options.body));
    return {ok:true,json:async()=>({status:"EXPERIMENTAL",route:mode==="hybrid"?"NEURAL_C17":"C17",observation_state:"UNKNOWN",result:{text:"<experimental output>",stop_reason:"TOKEN_LIMIT"},truth:null})};
  };
  vm.runInNewContext(code,{document,fetch,confirm:()=>true});
  await new Promise(resolve=>setImmediate(resolve));
  assert.match(element("mode").textContent,/INSTALLED_EXPERIMENTAL_HOLD_REFERENCE/);
  assert.equal(element("hybrid-help").hidden,mode!=="hybrid");
  if (mode==="hybrid") { element("activate").onclick(); await new Promise(resolve=>setImmediate(resolve)); assert.match(element("status").textContent,/ACTIVATED_EXPERIMENTAL/); }
  for (let i=0;i<13;i++) {
    element("prompt").value = "turn"+i+":";
    await element("run").onclick();
  }
  assert.equal(sent.length,13);
  assert.deepEqual(sent[12],{prompt:"turn12:",limit:3,persist:false});
  assert.ok(!element("result").textContent.includes("turn0:"));
  assert.ok(element("result").textContent.includes("turn1:"));
  assert.ok(element("result").textContent.includes("<experimental output>"));
  assert.match(element("result").textContent,/EXPERIMENTAL · (NEURAL_C17|C17) · UNKNOWN · TOKEN_LIMIT/);
  element("persist").checked = true;
  await element("run").onclick();
  assert.equal(sent[13].persist,mode==="hybrid");
  element("clear").onclick();
  assert.equal(element("result").textContent,"");
}
(async()=>{await scenario("c17");await scenario("hybrid");console.log("AR06 transcript C17 + Hybrid PASS (fake DOM)");})()
  .catch(error=>{console.error(error);process.exitCode=1;});

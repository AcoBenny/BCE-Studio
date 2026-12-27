/* Development-only Chromium interaction with deterministic HTTP fixture.
   Never a product model or actual inference. No dependencies bundled/downloaded. */
const assert=require("node:assert/strict"),http=require("node:http"),fs=require("node:fs"),path=require("node:path");
const {chromium}=require("playwright");
let task=null,active=false;
const roles={Rapid:{name:"fixture.gguf"},Mediu:{name:null},Complex:{name:null}};
const server=http.createServer((req,res)=>{
  const reply=(value)=>{res.setHeader("Content-Type","application/json");res.end(JSON.stringify(value));};
  if(req.url==="/api/config")return reply({config:{models:{Rapid:"fixture.gguf"}},runtime_status:"CPU_ARCHIVE_IDENTITY_MATCH_NOT_ADMITTED"});
  if(req.url==="/api/status")return reply({status:active?"BUSY":"CONFIGURED_NOT_ADMITTED",roles,active,task});
  if(req.url==="/api/generate"){
    active=true;task={id:"test-1",status:"EXECUTION_PENDING",phase:"VERIFYING",role:"Rapid",device:"CPU",context_tokens:256,max_tokens:64,activity:{step:"MODEL_SHA256",bytes_done:50,bytes_total:100},telemetry:{cpu_percent:18,ram_available:4*1024**3},elapsed_ms:1000,activity_age_ms:500,stream_text:""};
    return reply(task);
  }
  const rel={"/":"ann_ui.html","/ann_ui.css":"ann_ui.css","/ann_ui.js":"ann_ui.js"}[req.url];
  if(!rel){res.writeHead(404);return res.end();}
  res.setHeader("Content-Type",rel.endsWith(".js")?"text/javascript":rel.endsWith(".css")?"text/css":"text/html");
  res.end(fs.readFileSync(path.join(__dirname,rel)));
});
(async()=>{
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  let browser;
  try{
    browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||"/usr/bin/chromium",headless:true,args:["--no-sandbox"]});
    const page=await browser.newPage({viewport:{width:1440,height:900}});const errors=[];
    page.on("pageerror",e=>errors.push(String(e)));
    await page.goto("http://127.0.0.1:"+server.address().port+"/#fixture");
    await page.locator("#send").waitFor();
    await page.waitForFunction(()=>!document.getElementById("send").disabled);
    await page.locator("#prompt").fill("salut");await page.locator("#send").click();
    await page.waitForFunction(()=>document.querySelector("#live-pulse").classList.contains("running")&&!document.querySelector("#hash-progress").hidden);
    assert.equal(await page.locator("#hash-progress").evaluate(e=>e.value),50);
    assert.match(await page.locator("#live-cpu").innerText(),/18%/);
    assert.match(await page.locator("#reasoning-text").innerText(),/nu a furnizat/);
    task={...task,phase:"GENERATING",activity:{},stream_text:"hello",stream_chunks:1};
    await page.waitForFunction(()=>document.querySelector(".bubble.partial")?.textContent.includes("hello"));
    assert.equal(await page.locator("#hash-progress").isHidden(),true);
    active=false;task={...task,status:"HOLD_PILOT",phase:"HOLD",reason:"HOLD_GOVERNOR_REVALIDATION",diagnostics:{revalidation:{stage:"BEFORE_RESUME",status:"HOLD_ACTIVE_BUDGET",reason:"CAPACITY_OR_RESERVE_RAM"}}};
    await page.waitForFunction(()=>document.querySelector(".bubble.error")?.textContent.includes("CAPACITY_OR_RESERVE_RAM"));
    assert.equal(await page.locator("#live-pulse").evaluate(e=>e.classList.contains("running")),false);
    assert.equal(await page.locator(".bubble.partial").count(),0);
    assert.equal(await page.locator("#send").isEnabled(),true);
    assert.deepEqual(errors,[]);
    console.log("PASS Chromium actual UI: activity bar, measured CPU, stream, precise HOLD, release/idle, no fake summary");
  }finally{if(browser)await browser.close();server.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});

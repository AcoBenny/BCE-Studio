const schema={"voltage":["obj","U"],"resistance":["obj","R"],"current":["obj","I"],"power":["obj","P"],"potential":["obj","U"],"amps":["obj","I"],"load":["obj","R"],"watts":["obj","P"],"length":["obj","L"],"width":["obj","W"],"height":["obj","H"],"area":["obj","AREA"],"volume":["obj","VOL"],"area2":["obj","AREA"],"x_length":["obj","X"],"y_length":["obj","Y"],"z_length":["obj","Z"],"voltage2":["obj","U"],"current2":["obj","I"],"power2":["obj","P"]};
function corpus(base){
 const schema={...base};for(const [p,t] of Object.entries({current3:"I",voltage3:"U",area3:"AREA",area4:"AREA",volume2:"VOL",length2:"L",x_length2:"X",y_length2:"Y"}))schema[p]=["obj",t];
 const dims={U:[1,0,0],R:[1,-1,0],I:[0,1,0],P:[1,1,0],L:[0,0,1],W:[0,0,1],H:[0,0,1],X:[0,0,1],Y:[0,0,1],Z:[0,0,1],AREA:[0,0,2],VOL:[0,0,3]};
 const pos=new Set(["R","L","W","H"]);const gcd=(a,b)=>b===0n?(a<0n?-a:a):gcd(b,a%b);
 const f=(a,b=1n)=>{if(!b)return null;if(b<0n){a=-a;b=-b}const g=gcd(a,b);return[a/g,b/g]};
 const parse=x=>x===null?null:f(...x.split("/").map(BigInt));const str=x=>x===null?null:x[1]===1n?String(x[0]):`${x[0]}/${x[1]}`;
 const op=(t,o,a,b)=>{if(!a||!b)return null;const v=o==="add"?f(a[0]*b[1]+b[0]*a[1],a[1]*b[1]):o==="mul"?f(a[0]*b[0],a[1]*b[1]):f(a[0]*b[1],a[1]*b[0]);return v&&pos.has(t)&&v[0]<=0n?null:v};
 const F=(roles,rules)=>({roles,rules});
 const e=["voltage","potential","resistance"],q=[["voltage2","add","voltage","potential"],["current2","div","voltage2","resistance"]];
 const shape=(l,w,h,signed)=>{const a=[l,w],m=[["area2","mul",l,w],["area","add","area2","area2"]];return {train:[F(a,m),F(a,[...m,["area3","add","area","area"]]),F(a,[...m,["volume","mul","area",l]]),F(a,[...m,[signed?"x_length2":"length2","div","area",w]]),F([...a,h],[...m,["volume","mul","area",h]])],test:[F(a,[...m,["volume","mul","area",w]]),F(a,[...m,["area3","add","area","area2"]])],retention:[F([...a,h],[...m,["volume","mul","area",h],["area3","div","volume",w]])]}}
 const forms={electrical:{train:[F(e,q),F(e,[...q,["current3","add","current2","current2"]]),F(e,[...q,["voltage3","mul","current2","resistance"]]),F(e,[...q,["power","mul","current2","voltage"]]),F([...e,"amps"],[...q,["current","add","current2","amps"]])],test:[F(e,[...q,["current3","add","current2","current2"],["voltage3","mul","current3","resistance"]]),F(e,[...q,["amps","div","potential","resistance"],["current","add","current2","amps"]])],retention:[F([...e,"amps"],[...q,["current","add","current2","amps"],["power","mul","current","voltage"]])]},geometry:shape("length","width","height",false),abstract:shape("x_length","y_length","z_length",true)};
 const tasks=[],used=new Map(),stats={arithmetic:0,dim_valid:0,intended_invalid:0,domain:0,overlaps:0};
 function contract(roles){return JSON.stringify(roles.map(p=>schema[p][1]))}
 function shapeKey(form){const env=Object.fromEntries(form.roles.map((p,i)=>[p,[schema[p][1],"input",i]]));for(const [p,o,l,r] of form.rules){let a=env[l],b=env[r];if(["add","mul"].includes(o)&&JSON.stringify(a)>JSON.stringify(b))[a,b]=[b,a];env[p]=[schema[p][1],o,a,b]}return JSON.stringify(env[form.rules.at(-1)[0]])}
 const structural={};for(const [family,g] of Object.entries(forms)){structural[family]={train:g.train.map(shapeKey),test:g.test.map(shapeKey),retention:g.retention.map(shapeKey)};const z=new Set(structural[family].train);if(z.size!==5||[...structural[family].test,...structural[family].retention].some(k=>z.has(k)))throw Error("root overlap")}
 for(const split of ["train","test","retention"])for(const seed of [701,809,907])for(const [family,g] of Object.entries(forms)){
 let rng=(Math.imul(seed,7919)+Math.imul(family.length,997)+({train:1,test:2,retention:3}[split])*31337)>>>0; const rand=n=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return(rng>>>8)%n};
 function add(form,kind,suffix){const roles=form.roles,rules=form.rules,root=rules.at(-1)[0],id=`r2_${seed}_${family}_${suffix}`,samples=[],seen=new Set(),key=contract(roles);if(!used.has(key))used.set(key,new Set());const blocked=used.get(key);
 const known=new Set(roles);let valid=true;
 for(const [p,o,l,r] of rules){if(!known.has(l)||!known.has(r)||known.has(p))throw Error("dependency");const a=dims[schema[l][1]],b=dims[schema[r][1]],c=dims[schema[p][1]],v=o==="add"?a:a.map((x,i)=>o==="mul"?x+b[i]:x-b[i]);if(o==="add"&&JSON.stringify(a)!==JSON.stringify(b)||JSON.stringify(v)!==JSON.stringify(c))valid=false;known.add(p)}
 if(valid===(kind==="invalid"))throw Error("validity mismatch");if(valid)stats.dim_valid++;else stats.intended_invalid++;
 const value=x=>{const env=Object.fromEntries(roles.map((p,i)=>[p,parse(x[i])]));for(const [p,o,l,r] of rules)env[p]=op(schema[p][1],o,env[l],env[r]);return str(env[root])};
 let attempts=0;while(samples.length<14){if(++attempts>200000)throw Error("sample cap");const x=roles.map(p=>{const t=schema[p][1],n=pos.has(t)?1+rand(16):(rand(32)<16?-1:1)*(1+rand(16));return str(f(BigInt(n),BigInt(1+rand(16))))});const k=JSON.stringify(x);if(seen.has(k)||(kind==="normal"&&blocked.has(k)))continue;seen.add(k);if(kind==="normal")blocked.add(k);let y=kind==="invalid"?null:value(x);if(y===null&&kind==="normal")throw Error("normal guard");samples.push({x,y})}
 if(kind==="conflicting")samples[1]={x:samples[0].x,y:samples[0].y==="1"?"2":"1"};
 stats.domain+=14;stats.arithmetic+=kind==="invalid"?0:kind==="conflicting"?13:14;
 tasks.push({id,seed,family,split,kind,roles,rules,root,initial:samples.slice(0,2),pool:samples.slice(2,8),holdout:samples.slice(8)});
 }
 g[split].forEach((x,i)=>add(x,"normal",split+i));
 if(split==="test"){add(g.train[0],"conflicting","conflict");add(F(["length","width"],[["volume","add","length","width"]]),"invalid","invalid")}
 }
 return {format:"raca-dev010r2-corpus-v1",seeds:[701,809,907],scope:"90 new tasks, 45 training,18 normal test,18 negative controls,9 structural retention; three fixed families and three seeds; no independent family holdout",limits:{generation:100000,candidates:4096,evaluations:16384,labels:4,distinct_ops:4,unfolded_ops:8,input_count:4,wall_seconds:10,state_bytes:1048576},work_caps:[4096,16384,100000],schema,tasks,structural,stats};
}
console.log(JSON.stringify(corpus(schema),null,2));

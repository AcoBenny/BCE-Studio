const schema = {"voltage":["obj","U"],"resistance":["obj","R"],"current":["obj","I"],"power":["obj","P"],"potential":["obj","U"],"amps":["obj","I"],"load":["obj","R"],"watts":["obj","P"],"length":["obj","L"],"width":["obj","W"],"height":["obj","H"],"area":["obj","AREA"],"volume":["obj","VOL"],"area2":["obj","AREA"],"x_length":["obj","X"],"y_length":["obj","Y"],"z_length":["obj","Z"],"voltage2":["obj","U"],"current2":["obj","I"],"power2":["obj","P"]};
function generate(schema){
 const pos=new Set(["R","L","W","H"]);const gcd=(a,b)=>b===0n?(a<0n?-a:a):gcd(b,a%b);
 const frac=(a,b=1n)=>{if(b===0n)return null;if(b<0n){a=-a;b=-b}const g=gcd(a,b);return [a/g,b/g]};
 const txt=v=>v===null?null:v[1]===1n?String(v[0]):`${v[0]}/${v[1]}`;
 const parse=v=>v===null?null:frac(...v.split("/").map(BigInt));
 const calc=(t,o,a,b)=>{if(a===null||b===null)return null;let v=o==="add"?frac(a[0]*b[1]+b[0]*a[1],a[1]*b[1]):o==="mul"?frac(a[0]*b[0],a[1]*b[1]):frac(a[0]*b[1],a[1]*b[0]);return v&&pos.has(t)&&v[0]<=0n?null:v};
 const forms={
 electrical:{train:[["voltage","resistance","potential"],["current","div","voltage","resistance"],["power","mul","current","potential"]],train2:[["voltage","potential","amps"],["voltage2","add","voltage","potential"],["power","mul","voltage2","amps"]],test:[["voltage","resistance","potential"],["voltage2","add","voltage","potential"],["current","div","voltage2","resistance"],["power","mul","current","voltage2"]],test2:[["voltage","potential","amps"],["power2","mul","voltage","amps"],["watts","mul","potential","amps"],["power","add","power2","watts"]]},
 geometry:{train:[["length","width"],["area","mul","length","width"]],train2:[["length","width","height"],["area2","mul","length","width"],["area","add","area2","area2"]],test:[["length","width","height"],["area","mul","length","height"],["volume","mul","area","width"]],test2:[["length","width","height"],["area2","mul","width","height"],["area","add","area2","area2"]]},
 abstract:{train:[["x_length","y_length"],["area","mul","x_length","y_length"]],train2:[["x_length","y_length","z_length"],["area2","mul","x_length","z_length"],["area","add","area2","area2"]],test:[["x_length","y_length","z_length"],["area","mul","y_length","z_length"],["volume","mul","area","x_length"]],test2:[["x_length","y_length","z_length"],["area2","mul","y_length","z_length"],["area","add","area2","area2"]]}
 };
 const tasks=[];for(const seed of [101,211,307])for(const [family,fs] of Object.entries(forms)){
 let rng=(seed*997+family.length*7919)>>>0; const rand=n=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng%n};
 function add(form,split,kind,suffix){const roles=form[0],rules=form.slice(1),root=rules.at(-1)[0],id=`d10_${seed}_${family}_${suffix}`,samples=[],seen=new Set();
 const value=x=>{const env=Object.fromEntries(roles.map((p,i)=>[p,parse(x[i])]));for(const [p,o,a,b] of rules)env[p]=calc(schema[p][1],o,env[a],env[b]);return txt(env[root])};
 while(samples.length<14){let x=roles.map(p=>{const t=schema[p][1],n=pos.has(t)?1+rand(12):rand(25)-12;return txt(frac(BigInt(n),BigInt(1+rand(7))))});if(kind==="alias"){x[2]=x[1]}if(kind==="different_alias"&&samples.length<2)x[2]=x[1];const k=JSON.stringify(x);if(seen.has(k))continue;seen.add(k);samples.push({x,y:value(x)})}
 if(kind==="conflicting"){samples[1]={x:samples[0].x,y:samples[0].y==="1"?"2":"1"}}
 if(kind==="invalid"){for(const s of samples)s.y=null}
 tasks.push({id,seed,family,split,kind,roles,rules,root,initial:samples.slice(0,2),pool:samples.slice(2,8),holdout:samples.slice(8)});
 }
 for(const name of ["train","train2","test","test2"])add(fs[name],name.startsWith("train")?"train":"test","normal",name);
 if(family==="electrical"){add([["voltage","current","amps"],["power","mul","voltage","current"]],"test","alias","alias");add([["voltage","current","amps"],["power","mul","voltage","current"]],"test","different_alias","different_alias")}
 else{add(fs.train,"test","conflicting","conflict");add([["length","width"],["volume","add","length","width"]],"test","invalid","invalid")}
 }
 return {format:"raca-dev010-corpus-v1",seeds:[101,211,307],scope:"54 task stratified sample: 18 train, 18 normal heldout, 18 controls; selected before implementation to bound one Windows job; seeds independent within fixed template families; not independent family-held-out evidence",limits:{generation:100000,candidates:4096,evaluations:16384,labels:4,distinct_ops:4,unfolded_ops:8,input_count:4,wall_seconds:10,state_bytes:1048576},schema,tasks};
}
console.log(JSON.stringify(generate(schema), null, 2));

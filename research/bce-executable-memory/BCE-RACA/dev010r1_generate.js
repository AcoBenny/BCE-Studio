const schema={"voltage":["obj","U"],"resistance":["obj","R"],"current":["obj","I"],"power":["obj","P"],"potential":["obj","U"],"amps":["obj","I"],"load":["obj","R"],"watts":["obj","P"],"length":["obj","L"],"width":["obj","W"],"height":["obj","H"],"area":["obj","AREA"],"volume":["obj","VOL"],"area2":["obj","AREA"],"x_length":["obj","X"],"y_length":["obj","Y"],"z_length":["obj","Z"],"voltage2":["obj","U"],"current2":["obj","I"],"power2":["obj","P"]};
function corpus(schema){
 const gcd=(a,b)=>b===0n?(a<0n?-a:a):gcd(b,a%b);
 const f=(a,b=1n)=>{if(!b)return null;if(b<0n){a=-a;b=-b}const g=gcd(a,b);return[a/g,b/g]};
 const parse=x=>x===null?null:f(...x.split("/").map(BigInt));const str=x=>x===null?null:x[1]===1n?String(x[0]):`${x[0]}/${x[1]}`;
 const pos=new Set(["R","L","W","H"]);const op=(t,o,a,b)=>{if(!a||!b)return null;const v=o==="add"?f(a[0]*b[1]+b[0]*a[1],a[1]*b[1]):o==="mul"?f(a[0]*b[0],a[1]*b[1]):f(a[0]*b[1],a[1]*b[0]);return v&&pos.has(t)&&v[0]<=0n?null:v};
 // Shared typed motifs across distinct roots: (voltage + potential)/resistance;
 // area2=length*width, area=area2+area2; signed abstract analogs.
 const q=[["voltage2","add","voltage","potential"],["current2","div","voltage2","resistance"]];
 const g=[["area2","mul","length","width"],["area","add","area2","area2"]];
 const a=[["area2","mul","x_length","y_length"],["area","add","area2","area2"]];
 const F=(roles,rules)=>({roles,rules});
 const forms={
 electrical:{train:[F(["voltage","potential","resistance"],q),F(["voltage","potential","resistance"],[...q,["power","mul","current2","voltage"]]),F(["voltage","potential","resistance","amps"],[...q,["current","add","current2","amps"]]),F(["voltage","potential","resistance"],[...q,["power","mul","current2","potential"]])],test:[F(["voltage","potential","resistance"],[...q,["power","mul","current2","voltage2"]]),F(["voltage","potential","resistance","amps"],[...q,["current","add","current2","current2"]])],retention:[F(["voltage","potential","resistance","amps"],[...q,["current","add","amps","current2"]])]},
 geometry:{train:[F(["length","width"],g),F(["length","width","height"],[...g,["volume","mul","area","height"]]),F(["length","width","height"],[...g,["x_length","div","area","height"]]),F(["length","width"],[...g,["volume","mul","area","length"]])],test:[F(["length","width"],[...g,["volume","mul","area","width"]]),F(["length","width","height"],[...g,["y_length","div","area","width"]])],retention:[F(["length","width","height"],[...g,["volume","mul","height","area"]])]},
 abstract:{train:[F(["x_length","y_length"],a),F(["x_length","y_length","z_length"],[...a,["volume","mul","area","z_length"]]),F(["x_length","y_length"],[...a,["volume","mul","area","x_length"]]),F(["x_length","y_length","z_length"],[...a,["length","div","area","z_length"]])],test:[F(["x_length","y_length"],[...a,["volume","mul","area","y_length"]]),F(["x_length","y_length","z_length"],[...a,["width","div","area","x_length"]])],retention:[F(["x_length","y_length","z_length"],[...a,["volume","mul","z_length","area"]])]}
 };
 const tasks=[];for(const seed of [401,503,607])for(const [family,groups] of Object.entries(forms)){
 let rng=(seed*997+family.length*7919)>>>0; const rand=n=>{rng=(Math.imul(rng,1664525)+1013904223)>>>0;return (rng>>>8)%n};
 function add(form,split,kind,suffix){const roles=form.roles,rules=form.rules,root=rules.at(-1)[0],id=`r1_${seed}_${family}_${suffix}`,samples=[],seen=new Set();
 const value=x=>{const env=Object.fromEntries(roles.map((p,i)=>[p,parse(x[i])]));for(const [p,o,l,r] of rules)env[p]=op(schema[p][1],o,env[l],env[r]);return str(env[root])};
 while(samples.length<14){let x=roles.map(p=>{const t=schema[p][1],n=pos.has(t)?1+rand(15):rand(31)-15;return str(f(BigInt(n),BigInt(1+rand(13))))});if(kind==="alias")x[2]=x[1];if(kind==="different_alias"&&samples.length<2)x[2]=x[1];const k=JSON.stringify(x);if(seen.has(k))continue;seen.add(k);samples.push({x,y:value(x)})}
 if(kind==="conflicting")samples[1]={x:samples[0].x,y:samples[0].y==="1"?"2":"1"};
 if(kind==="invalid")for(const row of samples)row.y=null;
 tasks.push({id,seed,family,split,kind,roles,rules,root,initial:samples.slice(0,2),pool:samples.slice(2,8),holdout:samples.slice(8)});
 }
 for(const [split,rows] of Object.entries(groups))rows.forEach((f,i)=>add(f,split,"normal",split+i));
 if(family==="electrical"){const f=F(["voltage","current","amps"],[["power","mul","voltage","current"]]);add(f,"test","alias","alias");add(f,"test","different_alias","different_alias")}
 else{add(groups.train[0],"test","conflicting","conflict");add(F(["length","width"],[["volume","add","length","width"]]),"test","invalid","invalid")}
 }
 return {format:"raca-dev010r1-corpus-v1",seeds:[401,503,607],scope:"81 new tasks: 36 train,18 normal test,18 control,9 retention; three fixed families and three value seeds; separate retention values; no independent family holdout",limits:{generation:100000,candidates:4096,evaluations:16384,labels:4,distinct_ops:4,unfolded_ops:8,input_count:4,wall_seconds:10,state_bytes:1048576},work_caps:[4096,16384,100000],schema,tasks};
}
function disjoint(data){
 const train=new Map(),test=new Map(),changes=[];
 const pos=new Set(["R","L","W","H"]);const gcd=(a,b)=>b===0n?(a<0n?-a:a):gcd(b,a%b);
 const f=(a,b=1n)=>{if(!b)return null;if(b<0n){a=-a;b=-b}const g=gcd(a,b);return[a/g,b/g]};
 const parse=x=>x===null?null:f(...x.split("/").map(BigInt));const str=x=>x===null?null:x[1]===1n?String(x[0]):`${x[0]}/${x[1]}`;
 const op=(t,o,a,b)=>{if(!a||!b)return null;const v=o==="add"?f(a[0]*b[1]+b[0]*a[1],a[1]*b[1]):o==="mul"?f(a[0]*b[0],a[1]*b[1]):f(a[0]*b[1],a[1]*b[0]);return v&&pos.has(t)&&v[0]<=0n?null:v};
 const rows=t=>["initial","pool","holdout"].flatMap(k=>t[k].map((r,i)=>({r,k,i})));
 // Contract is ordered input types, not literal predicate names: avoid renamed aliases leaking vectors.
 const role=t=>JSON.stringify(t.roles.map(x=>data.schema[x][1]));
 for(const t of data.tasks.filter(t=>t.split==="train")){
   const k=role(t);if(!train.has(k))train.set(k,new Set());for(const {r} of rows(t))train.get(k).add(JSON.stringify(r.x));
 }
 for(const phase of ["test","retention"]){
   for(const t of data.tasks.filter(t=>t.split===phase&&t.kind==="normal")){
    const k=role(t),blocked=new Set([...(train.get(k)||[]),...(phase==="retention"?test.get(k)||[]:[])]);
    const used=new Set(rows(t).map(({r})=>JSON.stringify(r.x)));
    for(const {r,k:section,i} of rows(t)){
      const old=JSON.stringify(r.x);
      if(blocked.has(old)){
        let replacement=null;
        const oldx=r.x.slice();
        for(let j=1;j<=16&&!replacement;j++)for(let den=1;den<=16&&!replacement;den++){
          const x=oldx.slice();x[0]=str(f(BigInt(j),BigInt(den)));
          const kx=JSON.stringify(x);if(!blocked.has(kx)&&!used.has(kx))replacement=x;
        }
        if(!replacement)throw Error("no disjoint vector");
        const env=Object.fromEntries(t.roles.map((p,i)=>[p,parse(replacement[i])]));
        for(const [p,o,l,r] of t.rules)env[p]=op(data.schema[p][1],o,env[l],env[r]);
        const oldy=r.y;r.x=replacement;r.y=str(env[t.root]);used.add(JSON.stringify(replacement));
        changes.push({id:t.id,section,index:i,old_x:oldx,old_y:oldy,new_x:r.x,new_y:r.y});
      }
    }
    if(phase==="test"){if(!test.has(k))test.set(k,new Set());for(const {r} of rows(t))test.get(k).add(JSON.stringify(r.x))}
   }
 }
 data.preflight_amendment={reason:"Cross-phase vector overlap detected before candidate implementation; explicit deterministic repair of normal evaluation/retention values only, original corpus preserved at previous freeze. Controls intentionally outside this split rule.",changes};
 return data;
}
console.log(JSON.stringify(disjoint(corpus(schema)),null,2));

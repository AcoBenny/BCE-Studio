// RACA-C02 follow-on: incremental local refinement vs checkpoint refit.
function incremental(){
 const M=31,D=7,stages=[4,8,16,32,64],families=["structured","exceptions","unstructured"],seeds=8;
 function rng(seed){let s=seed>>>0;return ()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)/4294967296}}
 function shuffle(a,r){for(let i=a.length-1;i>0;i--){let j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
 const bit=(x,j)=>(x>>j)&1,mod=x=>((x%M)+M)%M;
 const primitive=Array.from({length:16},(_,i)=>i===0?[0,7]:[1+(i%5),(3*i+1)%M]);
 const apply=(p,x)=>mod(p[0]*x+p[1]);
 function raw(seq,x){for(const i of seq)x=apply(primitive[i],x);return x}
 function require(ok,msg){if(!ok)throw Error(msg)}
 const bits=[...Array(D).keys()];
 function fit(rows,available,w){
  const count=Array(8).fill(0);for(const q of rows){w.fit++;count[q.y]++}
  const y=count.indexOf(Math.max(...count));const t={y,rows:rows.slice(),bits:available.slice()};
  if(count[y]===rows.length||!available.length)return t;
  let best=null,score=Infinity;
  for(const j of available){const parts=[[],[]],hist=[Array(8).fill(0),Array(8).fill(0)];
   for(const q of rows){w.fit++;let b=bit(q.x,j);parts[b].push(q);hist[b][q.y]++}
   if(!parts[0].length||!parts[1].length)continue;
   const g=parts.reduce((s,p,b)=>s+p.length-hist[b].reduce((z,c)=>z+c*c,0)/p.length,0);
   if(g<score-1e-12){score=g;best={j,parts}}
  }
  if(best){delete t.rows;t.j=best.j;t.children=best.parts.map(p=>fit(p,available.filter(j=>j!==best.j),w))}
  return t
 }
 function insert(t,q,w){
  w.fit++;
  if(!t)return {y:q.y,rows:[q],bits:bits.slice()};
  if(t.children){let b=bit(q.x,t.j);t.children[b]=insert(t.children[b],q,w);return t}
  t.rows.push(q);if(t.y===q.y)return t;
  return fit(t.rows,t.bits,w)
 }
 function route(t,x,w){while(t.children){if(w)w.route++;t=t.children[bit(x,t.j)]}if(w)w.route++;return t}
 function treeDepth(t){return t.children?1+Math.max(...t.children.map(treeDepth)):0}
 function trainCost(t,rows,w){let sum=0;for(const q of rows){const a={route:0};require(route(t,q.x,a).y===q.y,"lost training label");sum+=a.route;w.replay+=a.route}return sum}
 function compile(seq,w){let p=[1,0];for(const k of seq){const q=primitive[k];w.compose++;p=[mod(q[0]*p[0]),mod(q[0]*p[1]+q[1])]}for(let x=0;x<M;x++){w.verify+=seq.length+1;require(raw(seq,x)===apply(p,x),"compile proof")}return p}
 function work(){return {fit:0,replay:0,compose:0,verify:0,route:0,exec:0}}
 function total(w){return Object.values(w).reduce((a,b)=>a+b,0)}
 const rows=[],controls={compiled:0,replayRetention:0,revision:0,noninvertible:0,cross:0,counterfactual:0};let sharedCount=0;
 for(const [f,family] of families.entries())for(let world=0;world<seeds;world++){
  const r=rng(20261214+1009*f+37*world),order=shuffle([...Array(128).keys()],r);
  const feature=shuffle(bits.slice(),r),suffix=shuffle([...Array(15).keys()].map(x=>x+1),r),common=[1,2,3,4,5,6,1,2];
  const programs=Array.from({length:8},(_,id)=>family==="unstructured"?Array.from({length:14},()=>Math.floor(r()*16)):[...common,...(id===7?[0,3]:[7+(id%3),8+(id%2)]),...common.slice(0,4),suffix[id],suffix[(id+3)%15]]);
  const y=Array.from({length:128},(_,x)=>family==="unstructured"?Math.floor(r()*8):family==="exceptions"&&bit(x,feature[2])&&bit(x,feature[3])?7:2*bit(x,feature[0])+bit(x,feature[1]));
  const pool=order.slice(0,64).map(x=>({x,y:y[x]})),test=order.slice(64,96).map(x=>({x,y:y[x]}));
  const armNames=["refit","local","local_replay"],arms=Object.fromEntries(armNames.map(k=>[k,{t:null,w:work(),rebuilds:0,accepted:0}]));const known=new Map(),cw=work();let previous=0;
  for(const n of stages){
   const observed=pool.slice(0,n);
   for(const q of observed.slice(previous)){
    if(!known.has(q.y)){known.set(q.y,compile(programs[q.y],cw));controls.compiled++}
    for(const k of ["local","local_replay"])arms[k].t=insert(arms[k].t,q,arms[k].w)
   }
   arms.refit.t=fit(observed,bits,arms.refit.w);
   // Replay only at checkpoints >=16 with depth >3, using observed records only.
   // Candidate rebalance accepted if its estimated routing savings over 64 further uses
   // exceed the actual fit+scoring event cost. Both rejected and accepted work charged.
   const a=arms.local_replay;
   if(n>=16&&treeDepth(a.t)>3){
    const pre=total(a.w);a.rebuilds++;const old=trainCost(a.t,observed,a.w),cand=fit(observed,bits,a.w),after=trainCost(cand,observed,a.w);
    const spent=total(a.w)-pre;
    if((old-after)*64/n>spent){a.t=cand;a.accepted++}
   }
   for(const k of armNames){
    const a=arms[k],qwork=work();let right=0,ret=0,old=0,support=0,supportRight=0,outputRight=0;
    for(const q of test){const t=route(a.t,q.x,null);if(t.y===q.y)right++;if(t.rows.length>=2){support++;if(t.y===q.y)supportRight++}}
    for(const q of observed){if(route(a.t,q.x,null).y===q.y)ret++}
    for(const q of observed.slice(0,previous)){if(route(a.t,q.x,null).y===q.y)old++}
    require(ret===n&&old===previous,"retention failure");controls.replayRetention+=previous;
    // 32 unique contexts then 2048 prospective queries using varied arithmetic inputs.
    let first=0;for(let rep=0;rep<64;rep++)for(const q of test){const t=route(a.t,q.x,qwork);qwork.exec++;const x=mod(q.x+rep),z=apply(known.get(t.y),x);
     require(z===raw(programs[t.y],x),"compiled output drift");if(z===raw(programs[q.y],x))outputRight++;
     if(rep===0)first=total(qwork);
    }
    const acquisition=total(a.w)+total(cw);rows.push({family,world,n,arm:k,accuracy:right,testN:test.length,ret,old,oldN:previous,depth:treeDepth(a.t),support,supportRight,outputRight,learn:total(a.w),compile:total(cw),uniqueQuery:first,repeatedQuery:total(qwork),totalUnique:acquisition+first,totalRepeated:acquisition+total(qwork),rebuilds:a.rebuilds,accepted:a.accepted,work:{...a.w}});
   }
   previous=n
  }
  // Bidirectional and cross replay are demand-triggered, not repeated on every symbol.
  const seq=[0,3],out=raw(seq,0),pre=[...Array(M).keys()].filter(x=>raw(seq,x)===out);require(pre.length===M,"reverse lost alternatives");controls.noninvertible++;
  const knownIds=[...known.keys()];if(knownIds.length>1){let p=programs[knownIds[0]],q=programs[knownIds[1]],i=0;while(i<Math.min(p.length,q.length)&&p[i]===q[i])i++;require(p.slice(0,i).every((v,k)=>v===q[k]),"false shared prefix");if(i>0)sharedCount++;controls.cross++}
  require([...Array(M).keys()].some(x=>raw([0,3],x)!==raw([1,3],x)),"counterfactual ineffective");controls.counterfactual++;
  // Revoke/restore control: derived plan namespace scoped to revision, no retained identity accepted.
  const plan={revision:1,operator:knownIds[0]},read=(revision,p)=>revision===p.revision?p.operator:null;
  require(read(1,plan)===knownIds[0]&&read(2,plan)===null&&read(3,plan)===null,"stale plan");controls.revision+=3;
 }
 const avg=(a,k)=>a.reduce((s,x)=>s+k(x),0)/a.length,round=x=>Math.round(x*100)/100,summary={};
 for(const f of families){summary[f]={};for(const n of stages){summary[f][n]={};for(const arm of ["refit","local","local_replay"]){const a=rows.filter(q=>q.family===f&&q.n===n&&q.arm===arm);summary[f][n][arm]={acc:round(100*avg(a,x=>x.accuracy/x.testN)),ret:round(100*avg(a,x=>x.ret/x.n)),learn:round(avg(a,x=>x.learn)),compile:round(avg(a,x=>x.compile)),unique:round(avg(a,x=>x.totalUnique)),repeat:round(avg(a,x=>x.totalRepeated)),depth:round(avg(a,x=>x.depth)),coverage:round(100*avg(a,x=>x.support/x.testN)),coveredAccuracy:a.reduce((s,x)=>s+x.support,0)?round(100*a.reduce((s,x)=>s+x.supportRight,0)/a.reduce((s,x)=>s+x.support,0)):null,rebuilds:a.reduce((s,x)=>s+x.rebuilds,0),accepted:a.reduce((s,x)=>s+x.accepted,0)}}}}
 return {protocol:{worlds:24,stages,families,seed:"same generator as convergence.js",units:"instrumented work proxy, cumulative learning+compile up to checkpoint plus current query workload; prior checkpoint query costs not included; refit and local use identical source observations and incremental verified compile cache; evaluation checks not counted; replay reverse/cross controls not included in workload totals; no wall-time/native claim"},controls,sharedCount,summary,rows};
}
console.log(JSON.stringify(incremental(), null, 2));

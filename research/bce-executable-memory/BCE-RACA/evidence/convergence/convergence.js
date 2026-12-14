// RACA-C02 deterministic exploratory simulator; Node.js >=18, no dependencies.
function campaign(){
 const M=31,D=7,stages=[4,8,16,32,64],families=["structured","exceptions","unstructured"],seeds=8;
 function rng(seed){let s=seed>>>0;return ()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)/4294967296}}
 function shuffle(a,r){for(let i=a.length-1;i>0;i--){let j=Math.floor(r()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
 const bit=(x,j)=>(x>>j)&1,mod=x=>((x%M)+M)%M;
 // A primitive token denotes an affine operation; token 0 deliberately loses information.
 const primitive=Array.from({length:16},(_,i)=>i===0?[0,7]:[1+(i%5), (3*i+1)%M]);
 const apply=(p,x)=>mod(p[0]*x+p[1]);
 const compose=(p,q)=>[mod(q[0]*p[0]),mod(q[0]*p[1]+q[1])];
 function raw(seq,x,work){for(const i of seq){if(work)work.exec++;x=apply(primitive[i],x)}return x}
 function fresh(){return {fit:0,scan:0,compose:0,verify:0,replay:0,route:0,exec:0,prune:0}}
 function total(w){return Object.values(w).reduce((a,b)=>a+b,0)}
 function demand(ok,msg){if(!ok)throw Error(msg)}
 // Greedy categorical decision tree, identical for all three representation arms.
 function fit(rows,bits,w){
  const count=Array(8).fill(0);for(const r of rows){w.fit++;count[r.y]++}
  let mode=count.indexOf(Math.max(...count));const node={y:mode,n:rows.length,pure:count[mode]===rows.length};
  if(node.pure||!bits.length||rows.length<2)return node;
  let best=null,score=Infinity;
  for(const j of bits){
   const parts=[[],[]],hist=[Array(8).fill(0),Array(8).fill(0)];
   for(const r of rows){w.fit++;let b=bit(r.x,j);parts[b].push(r);hist[b][r.y]++}
   if(!parts[0].length||!parts[1].length)continue;
   const g=parts.reduce((s,p,b)=>s+p.length-hist[b].reduce((z,c)=>z+c*c,0)/p.length,0);
   if(g<score-1e-12){score=g;best={j,parts}}
  }
  if(best){node.j=best.j;node.children=best.parts.map(p=>fit(p,bits.filter(j=>j!==best.j),w))}
  return node
 }
 function predict(t,x,w){while(t.children){w.route++;t=t.children[bit(x,t.j)]}w.route++;return t.y}
 function depth(t){return t.children?1+Math.max(...t.children.map(depth)):0}
 function trainPrograms(rows,programs){return [...new Set(rows.map(r=>r.y))].sort((a,b)=>a-b).map(id=>({id,seq:programs[id].slice()}))}
 function compile(seq,w){let p=[1,0];for(const k of seq){w.compose++;p=compose(p,primitive[k])}for(let x=0;x<M;x++){w.verify++;let ref=x;for(const k of seq){w.verify++;ref=apply(primitive[k],ref)}demand(apply(p,x)===ref,"compile mismatch")}return p}
 // Re-Pair-like bounded recursive grammar: count non-overlapping pairs; charge each scan.
 function fold(programs,w){
  const seqs=programs.map(p=>({id:p.id,seq:p.seq.slice()})),defs=new Map(),flat=new Map(primitive.map((p,i)=>[i,p])),exp=new Map(primitive.map((p,i)=>[i,[i]]));
  let next=16,passes=0;
  while(passes++<24){
   const pairs=new Map();
   for(const p of seqs){for(let i=0;i+1<p.seq.length;i++){w.scan++;let key=p.seq[i]+","+p.seq[i+1];if(!pairs.has(key))pairs.set(key,[p.seq[i],p.seq[i+1]])}}
   let best=null,bestN=2;
   for(const [a,b] of pairs.values()){let n=0;for(const p of seqs){for(let i=0;i+1<p.seq.length;i++){w.scan++;if(p.seq[i]===a&&p.seq[i+1]===b){n++;i++}}}if(n>bestN){bestN=n;best=[a,b]}}
   if(!best)break;
   const id=next++, [a,b]=best, expanded=exp.get(a).concat(exp.get(b));defs.set(id,best);exp.set(id,expanded);
   w.compose++;const p=compose(flat.get(a),flat.get(b));flat.set(id,p);
   // Forward and reverse replay over entire finite domain; reverse returns all possible preimages.
   const inv=Array.from({length:M},()=>[]);
   for(let x=0;x<M;x++){let y=x;for(const k of expanded){w.verify++;y=apply(primitive[k],y)}w.verify++;demand(y===apply(p,x),"bad fold");inv[y].push(x)}
   for(let y=0;y<M;y++){let expected=[];for(let x=0;x<M;x++){w.replay++;if(apply(p,x)===y)expected.push(x)}demand(JSON.stringify(inv[y])===JSON.stringify(expected),"reverse mismatch")}
   for(const row of seqs){let q=[];for(let i=0;i<row.seq.length;i++){w.scan++;if(row.seq[i]===a&&row.seq[i+1]===b){q.push(id);i++}else q.push(row.seq[i])}row.seq=q}
  }
  for(const row of seqs){let rebuilt=row.seq.flatMap(i=>exp.get(i));w.replay+=rebuilt.length;demand(JSON.stringify(rebuilt)===JSON.stringify(programs.find(p=>p.id===row.id).seq),"lossy fold")}
  // Reachability GC on derived grammar; source traces remain untouched.
  const live=new Set();function mark(i){w.prune++;if(i<16||live.has(i))return;live.add(i);for(const j of defs.get(i))mark(j)}
  for(const row of seqs)for(const i of row.seq)mark(i);
  for(const i of defs.keys()){w.prune++;if(!live.has(i)){defs.delete(i);flat.delete(i);exp.delete(i)}}
  const slots=seqs.reduce((n,p)=>n+p.seq.length,0)+2*defs.size;
  return {seqs,defs,flat,slots,passes}
 }
 let rows=[],controls={reconstruction:0,retention:0,revision:0,noninvertible:0,counterfactual:0,authority:0},firstEx=null;
 for(const [f,family] of families.entries())for(let world=0;world<seeds;world++){
  const r=rng(20261214+1009*f+37*world),order=shuffle([...Array(128).keys()],r);
  const feature=shuffle([...Array(D).keys()],r),suffix=shuffle([...Array(15).keys()].map(x=>x+1),r);
  const common=[1,2,3,4,5,6,1,2];let programs=Array.from({length:8},(_,id)=>family==="unstructured"?Array.from({length:14},()=>Math.floor(r()*16)):[...common,...(id===7?[0,3]:[7+(id%3),8+(id%2)]),...common.slice(0,4),suffix[id],suffix[(id+3)%15]]);
  const y=Array.from({length:128},(_,x)=>family==="unstructured"?Math.floor(r()*8):family==="exceptions"&&bit(x,feature[2])&&bit(x,feature[3])?7:2*bit(x,feature[0])+bit(x,feature[1]));
  const pool=order.slice(0,64).map(x=>({x,y:y[x]})),test=order.slice(64,96).map(x=>({x,y:y[x]}));let previous=0;
  for(const n of stages){
   const observed=pool.slice(0,n),fitW=fresh(),t=fit(observed,[...Array(D).keys()],fitW),known=trainPrograms(observed,programs);
   const pRaw=new Map(known.map(p=>[p.id,p.seq])),cmpW=fresh(),cmp=new Map(known.map(p=>[p.id,compile(p.seq,cmpW)])),foldW=fresh(),g=fold(known,foldW),pFold=new Map(g.seqs.map(p=>[p.id,p.seq]));
   const rawSlots=known.reduce((s,p)=>s+p.seq.length,0);
   controls.reconstruction+=known.length;
   let right=0,retained=0,old=0;const evalW=fresh();for(const q of test)if(predict(t,q.x,evalW)===q.y)right++;
   for(const q of observed){if(predict(t,q.x,evalW)===q.y)retained++;}for(const q of observed.slice(0,previous)){if(predict(t,q.x,evalW)===q.y)old++;}
   controls.retention+=previous;previous=n;
   // Same held-out routes and inputs for all arms; hypothetical predictions not proofs.
   // First pass is unique contexts, long pass repeats exact contexts with DIFFERENT arithmetic input.
   const query={};for(const reps of [1,64]){
    const wr=fresh(),wc=fresh(),wf=fresh();let outputCorrect=0,agree=0;
    for(let rep=0;rep<reps;rep++)for(const q of test){
     const x=mod(q.x+rep),a=predict(t,q.x,wr),b=predict(t,q.x,wc),c=predict(t,q.x,wf);
     demand(a===b&&b===c,"route mismatch");
     const o=raw(pRaw.get(a),x,wr);wc.exec++;const z=apply(cmp.get(b),x);let k=x;
     for(const i of pFold.get(c)){wf.exec++;k=apply(g.flat.get(i),k)}
     demand(o===z&&z===k,"execution mismatch");agree++;if(o===raw(programs[q.y],x,null))outputCorrect++;
    }
    query[reps]={n:test.length*reps,agreement:agree,outputCorrect,raw:total(wr),compiled:total(wc),folded:total(wf)};
   }
   const fitCost=total(fitW),compileCost=total(cmpW),foldCost=total(foldW);
   // Forecast based ONLY on observed route mix, not held-out outcomes. Compare raw/compiled/folded.
   const uses=64*test.length;
   const avgRaw=observed.reduce((s,q)=>s+pRaw.get(q.y).length,0)/n,avgFold=observed.reduce((s,q)=>s+pFold.get(q.y).length,0)/n;
   const forecasts={raw:uses*avgRaw,compiled:compileCost+uses,folded:foldCost+uses*avgFold};
   const chosen=Object.keys(forecasts).sort((a,b)=>forecasts[a]-forecasts[b])[0];
   // All arms built for controlled experiment; never pretend the unused build overhead was free.
   const observedTotal=fitCost+compileCost+foldCost+query[64][chosen];
   rows.push({family,world,n,known:known.length,depth:depth(t),testCorrect:right,testN:test.length,retained,old,oldN:stages[stages.indexOf(n)-1]??0,rawSlots,foldSlots:g.slots,symbols:g.defs.size,fitW,cmpW,foldW,fitCost,compileCost,foldCost,query,chosen,observedTotal});
   if(!firstEx&&family==="exceptions"&&n===64)firstEx={world,original:known,compressed:g.seqs,definitions:[...g.defs]};
  }
  // Revision-bound derived plans: no cached prediction from old revision after change.
  const before=JSON.stringify(pool);let state={rev:1,observations:pool.slice()},plan={rev:state.rev,label:pool[0].y};
  function read(p,s){return p.rev===s.rev?p.label:null}
  demand(read(plan,state)===pool[0].y,"initial binding");state={rev:2,observations:pool.slice(1)};
  demand(read(plan,state)===null,"revoked stale");state={rev:3,observations:pool.slice()};demand(read(plan,state)===null,"restored stale");demand(JSON.stringify(pool)===before,"mutated source");controls.revision+=4;
  // Counterfactual and reverse non-injective controls; no logical inverse inferred.
  const seq=[0,3],map=compile(seq,fresh()),out=raw(seq,0,null),pre=[...Array(M).keys()].filter(x=>apply(map,x)===out);
  demand(pre.length===M,"non-injective reverse");controls.noninvertible++;
  const changed=[1,3];demand([...Array(M).keys()].some(x=>raw(seq,x,null)!==raw(changed,x,null)),"counterfactual ineffective");controls.counterfactual++;
  const unseen=test[0], exact=pool.find(q=>q.x===unseen.x);demand(exact===undefined,"holdout leaked");controls.authority++;
 }
 const avg=(a,k)=>a.reduce((s,x)=>s+k(x),0)/a.length;
 const round=x=>Math.round(x*100)/100;
 const summary={};
 for(const fam of families){summary[fam]={};for(const n of stages){const a=rows.filter(q=>q.family===fam&&q.n===n);
  summary[fam][n]={accuracy:round(100*avg(a,x=>x.testCorrect/x.testN)),retention:round(100*avg(a,x=>x.retained/x.n)),oldRetention:n===4?null:round(100*avg(a,x=>x.old/x.oldN)),depth:round(avg(a,x=>x.depth)),rawSlots:round(avg(a,x=>x.rawSlots)),foldSlots:round(avg(a,x=>x.foldSlots)),symbols:round(avg(a,x=>x.symbols)),fit:round(avg(a,x=>x.fitCost)),compile:round(avg(a,x=>x.compileCost)),fold:round(avg(a,x=>x.foldCost)),unique:["raw","compiled","folded"].map(m=>round(avg(a,x=>x.fitCost+(m==="raw"?0:m==="compiled"?x.compileCost:x.foldCost)+x.query[1][m]))),repeated:["raw","compiled","folded"].map(m=>round(avg(a,x=>x.fitCost+(m==="raw"?0:m==="compiled"?x.compileCost:x.foldCost)+x.query[64][m]))),chosen:Object.fromEntries(["raw","compiled","folded"].map(m=>[m,a.filter(x=>x.chosen===m).length])),adaptiveObservedTotal:round(avg(a,x=>x.observedTotal))};
 }}
 return {protocol:{M,D,stages,families,seeds,worlds:24,train:64,heldout:32,seed:"20261214+1009*family+37*world",units:"counts of explicitly instrumented fit/scan/compose/verify/replay/route/exec/prune events; not CPU cycles, elapsed time or native BCE work; no evaluator scoring charged; training trace source common; tree fit repeated from scratch each checkpoint; grammar dictionary representation slots exclude compiled coefficients, metadata and source bytes"},controls,summary,firstEx,rows};
}
console.log(JSON.stringify(campaign(), null, 2));

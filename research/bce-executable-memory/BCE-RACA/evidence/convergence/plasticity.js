// RACA-C02 bounded plasticity policy control; Node.js >=18.
function plasticity(){
 const M=31,L=16,CAP=2,WINDOW=128,N=1024,threshold=Math.ceil((L+M*(L+1))/(L-1));
 const mod=x=>((x%M)+M)%M,apply=(p,x)=>mod(p[0]*x+p[1]);
 const prim=Array.from({length:16},(_,i)=>i===0?[0,7]:[1+i%5,(3*i+1)%M]);
 function rng(seed){let s=seed>>>0;return ()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return (s>>>0)/4294967296}}
 function raw(seq,x,w){for(const i of seq){if(w)w.raw++;x=apply(prim[i],x)}return x}
 function require(b,m){if(!b)throw Error(m)}
 function compile(seq,w){let p=[1,0];for(const k of seq){w.compile++;const q=prim[k];p=[mod(q[0]*p[0]),mod(q[0]*p[1]+q[1])]}for(let x=0;x<M;x++){w.verify+=seq.length+1;require(raw(seq,x)===apply(p,x),"bad compile")}return p}
 const worlds=8,types=["hot","shift","random","scan"],policies=["direct","lru","second_touch","cost_gate"],rows=[];
 for(const [f,type] of types.entries())for(let world=0;world<worlds;world++){
  const r=rng(20261214+191*f+world),source=Array.from({length:8},()=>Array.from({length:L},()=>1+Math.floor(r()*15)));
  const updated=source.map(p=>p.slice());updated[0][L-1]=0;
  const req=Array.from({length:N},(_,i)=>{let id;
   if(type==="hot")id=r()<.82?0:1+Math.floor(r()*7);
   else if(type==="shift")id=r()<.82?Math.floor(i/256)%4:Math.floor(r()*8);
   else if(type==="random")id=Math.floor(r()*8);
   else id=i%8;
   return {id,x:Math.floor(r()*M),revision:i<512?1:i<768?2:3}
  });
  const original=JSON.stringify(source);
  for(const policy of policies){
   const w={raw:0,apply:0,compile:0,verify:0,lookup:0,policy:0,evict:0,revision:0},cache=new Map(),history=[],count=Array(8).fill(0);
   let rev=0,correct=0,hit=0,builds=0,evicts=0,invalidated=0,reactivated=0,ever=new Set(),phase=[];
   for(let i=0;i<req.length;i++){
    const q=req[i],programs=q.revision===2?updated:source;
    if(q.revision!==rev){w.revision++;invalidated+=cache.size;w.evict+=cache.size;cache.clear();history.length=0;count.fill(0);rev=q.revision}
    let out,plan=null;
    if(policy!=="direct"){
     w.lookup++;plan=cache.get(q.id);
     if(policy==="second_touch"||policy==="cost_gate"){
      history.push(q.id);count[q.id]++;w.policy+=2;
      if(history.length>WINDOW){count[history.shift()]--;w.policy++}
     }
     if(plan){require(plan.rev===rev,"stale plan");cache.delete(q.id);cache.set(q.id,plan);w.policy+=2;hit++}
     else if(policy==="lru"||count[q.id]>=(policy==="second_touch"?2:threshold)){
      if(cache.size>=CAP){cache.delete(cache.keys().next().value);evicts++;w.evict++}
      if(ever.has(rev+":"+q.id))reactivated++;
      ever.add(rev+":"+q.id);plan={rev,p:compile(programs[q.id],w)};cache.set(q.id,plan);w.policy++;builds++;
     }
    }
    if(plan){w.apply++;out=apply(plan.p,q.x)}else out=raw(programs[q.id],q.x,w);
    require(out===raw(programs[q.id],q.x,null),"wrong output after prune/revision");correct++;
    if((i+1)%256===0)phase.push(Object.values(w).reduce((a,b)=>a+b,0));
   }
   require(JSON.stringify(source)===original,"canonical source changed");
   rows.push({type,world,policy,correct,hit,builds,evicts,invalidated,reactivated,phase,w,total:Object.values(w).reduce((a,b)=>a+b,0)});
  }
 }
 const round=x=>Math.round(x*100)/100,summary={};for(const type of types){summary[type]={};for(const policy of policies){let a=rows.filter(q=>q.type===type&&q.policy===policy);const avg=k=>round(a.reduce((s,q)=>s+q[k],0)/a.length);summary[type][policy]={total:avg("total"),builds:avg("builds"),hits:avg("hit"),evicts:avg("evicts"),invalidated:avg("invalidated"),reactivated:avg("reactivated"),correct:a.reduce((s,q)=>s+q.correct,0),phase:a[0].phase.map((_,i)=>round(a.reduce((s,q)=>s+q.phase[i],0)/a.length))}}}
 return {protocol:{worlds:32,queriesPerArmPerWorld:N,capacity:CAP,window:WINDOW,threshold,revisionSequence:[1,2,3],units:"instrumented events, not elapsed time; raw oracle scoring excluded; revision 3 restores original source under new revision; classical cache-policy microbenchmark with known programs, not a developmental prediction test"},summary,rows};
}
console.log(JSON.stringify(plasticity(), null, 2));

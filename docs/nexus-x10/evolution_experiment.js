function run(){
const checks=[];function cycle(name,bad,good,expected){const a=bad(),b=good();if(JSON.stringify(a)===JSON.stringify(expected)||JSON.stringify(b)!==JSON.stringify(expected))throw Error(name);checks.push({name,before:a,after:b,expected})}
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
// H1 simulated file identity, not OS enforcement
const f={id:1,mtime:7,bytes:"abc",epoch:1},g={...f,bytes:"xyz"},h={...f,id:2},j={...f,epoch:2};
cycle("H1 same metadata mutation",()=>f.mtime===g.mtime,()=>f.bytes===g.bytes,false);
cycle("H1 replacement same bytes",()=>f.bytes===h.bytes,()=>f.id===h.id&&f.bytes===h.bytes,false);
cycle("H1 lease revocation",()=>f.id===j.id,()=>f.id===j.id&&f.epoch===j.epoch,false);
// H2 deterministic recurrent toy state, exact prefix not transformer KV
const step=(s,t)=>Math.imul(s^t,16777619)>>>0, fold=(ts,s=1)=>ts.reduce(step,s);
const prefix=(a,b)=>{let i=0;while(i<a.length&&i<b.length&&a[i]===b[i])i++;return i};
const old=[1,2,3],next=[1,9,3],p=prefix(old,next);
cycle("H2 divergent prefix",()=>fold(next.slice(old.length),fold(old)),()=>fold(next.slice(p),fold(next.slice(0,p))),fold(next));
cycle("H2 model seed mismatch",()=>fold([4],fold(old,1)),()=>fold([4],fold(old,2)),fold([...old,4],2));
cycle("H2 position reset",()=>fold([3],fold([1,2])),()=>fold([3]),fold([3]));
// H3 abstract integer memory and transfer costs
const layers=[4,4,4],fit=(cap,res,kv)=>{let n=0,u=res;for(const w of [...layers].reverse()){if(u+w+kv>cap)break;u+=w+kv;n++}return n};
cycle("H3 reserve omitted",()=>fit(12,0,0),()=>fit(12,4,0),2);
cycle("H3 KV omitted",()=>fit(12,4,0),()=>fit(12,4,2),1);
const choose=(cpu,gpu,transfer)=>gpu+transfer<cpu?"GPU":"CPU";
cycle("H3 transfer omitted",()=>choose(10,4,0),()=>choose(10,4,8),"CPU");
// bypass serialized UTF8 payload budget (not heap bound), full fixture identity
const bytes=s=>{let n=0;for(const c of s){const p=c.codePointAt(0);n+=p<128?1:p<2048?2:p<65536?3:4}return n};
const key=r=>JSON.stringify([r.model,r.context,r.prompt,r.seed,r.policy,r.tool]);
const a={model:"m",context:"c",prompt:"p",seed:1,policy:"v",tool:"none"},b={...a,seed:2};
cycle("B sampling identity",()=>a.prompt===b.prompt,()=>key(a)===key(b),false);
cycle("B UTF8 budget",()=>"😀".length,()=>bytes("😀"),4);
cycle("B oversized entry",()=>true,()=>bytes("😀")<=3,false);
function work(r){let x=1;const s=key(r);for(let i=0;i<12000;i++)x=step(x,s.charCodeAt(i%s.length));return x}
function adaptive(cap){const m=new Map();let used=0,hits=0,misses=0;return {call(r){const k=key(r);if(m.has(k)){hits++;return m.get(k).v}misses++;const v=work(r),n=bytes(k)+bytes(String(v));if(n<=cap){while(used+n>cap){const first=m.keys().next().value;used-=m.get(first).n;m.delete(first)}m.set(k,{v,n});used+=n}if(used>cap)throw Error("budget");return v},stats(){return {used,hits,misses}}}}
let seed=123;function rnd(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed}
const samples=[];for(const unique of [1,10,100])for(let rep=0;rep<5;rep++){const inputs=Array.from({length:100},(_,i)=>({...a,prompt:String(i%unique)}));const c=adaptive(8192);let base,got,bt,ct;const B=()=>{let t=Date.now();base=inputs.map(work);bt=Date.now()-t},C=()=>{let t=Date.now();got=inputs.map(r=>c.call(r));ct=Date.now()-t};const order=rnd()%2?"BC":"CB";if(order==="BC"){B();C()}else{C();B()}if(!eq(base,got))throw Error("parity");samples.push({unique,rep,order,baseline_ms:bt,cache_ms:ct,...c.stats()})}
return {checks,samples,scope:"CPU synthetic; H1/H2/H3 simulations; serialized payload budget only; no physical GPU or OS lease proof; cache admission is bounded not adaptive yet"};
}
console.log(JSON.stringify(run(),null,2));

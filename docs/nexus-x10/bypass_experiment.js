function run(){
// X10 CPU synthetic experiment; no LLM inference.
const assert=(x,m)=>{if(!x)throw Error(m)};
const task=(r)=>{let x=2166136261;const s=JSON.stringify([r.model,r.context,r.prompt]);for(let i=0;i<20000;i++)x=Math.imul(x^s.charCodeAt(i%s.length),16777619);return x>>>0};
const key=r=>JSON.stringify([r.model,r.context,r.prompt]);
function cache(k,limit=Infinity){const m=new Map();return r=>{const id=k(r);if(m.has(id))return m.get(id);const v=task(r);if(m.size>=limit)m.delete(m.keys().next().value);m.set(id,v);return v}}
const a={model:"A",context:"x",prompt:"hello"},b={...a,model:"B"},c={...a,context:"y"};
const results=[];
for(const [name,bad,good,inputs] of [
["model collision",cache(r=>r.prompt),cache(r=>JSON.stringify([r.model,r.prompt])),[a,b]],
["context collision",cache(r=>JSON.stringify([r.model,r.prompt])),cache(key),[a,c]],
["unbounded retention",(()=>{const m=new Map();return r=>{m.set(key(r),task(r));return m.size}})(),(()=>{const m=new Map();return r=>{if(m.size>=8)m.delete(m.keys().next().value);m.set(key(r),task(r));return m.size}})(),Array.from({length:32},(_,i)=>({...a,prompt:String(i)}))]
]){const expected=inputs.map(task);const old=inputs.map(bad),fixed=inputs.map(good);const memory=name==="unbounded retention";assert(memory?old.at(-1)>8:old.some((v,i)=>v!==expected[i]),name+" attack");assert(memory?fixed.every(v=>v<=8):fixed.every((v,i)=>v===expected[i]),name+" repair");results.push({name,old,fixed,expected:memory?null:expected})}
const samples=[];for(const unique of [1,10,100]){const inputs=Array.from({length:100},(_,i)=>({...a,prompt:String(i%unique)}));for(let rep=0;rep<5;rep++){const f=cache(key,128);let t=Date.now();const expected=inputs.map(task);const baseline=Date.now()-t;t=Date.now();const got=inputs.map(f);const cached=Date.now()-t;assert(got.every((v,i)=>v===expected[i]),"parity");samples.push({unique,rep,baseline_ms:baseline,cached_ms:cached})}}
return {results,samples};
}
console.log(JSON.stringify(run(),null,2));

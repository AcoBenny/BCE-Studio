function run(){
const scan=(a,q)=>q.reduce((s,x)=>s+Number(a.includes(x)),0);
const indexed=(a,q)=>{const h=new Set(a);return q.reduce((s,x)=>s+Number(h.has(x)),0)};
const cases=[1,1000].map(n=>({a:Array.from({length:4000},(_,i)=>i*2),q:Array.from({length:n},(_,i)=>7999-i)}));
const choose=(a,q,cap)=>q.length>32&&cap>=a.length?indexed:scan;
let checks=[];for(const c of cases){if(scan(c.a,c.q)!==indexed(c.a,c.q))throw Error("parity")}
for(const [n,c,cap,want] of [["small",cases[0],4000,scan],["large",cases[1],4000,indexed],["memory",cases[1],0,scan]]){if(choose(c.a,c.q,cap)!==want)throw Error(n);checks.push(n)}
const samples=[];let sink=0;for(let j=0;j<7;j++){let t={};for(const k of j%2?["adaptive","scan","indexed"]:["indexed","scan","adaptive"]){let s=Date.now();for(let i=0;i<30;i++)for(const c of cases)sink+=(k==="adaptive"?choose(c.a,c.q,4000):k==="scan"?scan:indexed)(c.a,c.q);t[k]=Date.now()-s}samples.push(t)}
return {samples,checks,sink,scope:"fixed heuristic, set construction included, logical entry cap not heap, no learned evolution or calibration cost; two fixture cases parity"}
}
console.log(JSON.stringify(run()));

function run(){
const a=Array.from({length:200000},(_,i)=>i%1000-500);
const separate=a=>a.map(x=>x*3+1).filter(x=>x%2===0).reduce((s,x)=>s+x,0);
const fused=a=>{let s=0;for(const x of a){let y=x*3+1;if(y%2===0)s+=y}return s};
const checks=[];function check(name,bad,good,want){if(bad===want||good!==want)throw Error(name);checks.push({name,bad,good,want})}
check("predicate moved before transform",a.filter(x=>x%2===0).map(x=>x*3+1).reduce((s,x)=>s+x,0),fused(a),separate(a));
let trace=[];[1,2].map(x=>{trace.push("m"+x);return x}).filter(x=>{trace.push("f"+x);return true});const want=trace.join(",");trace=[];for(const x of [1,2]){trace.push("m"+x);trace.push("f"+x)}const bad=trace.join(",");const guard=pure=>pure?"fused":"separate";check("effect order",bad,guard(false)==="separate"?want:bad,want);
const sparse=[1,,3];const naive=[...sparse].map(x=>x===undefined?99:x).reduce((s,x)=>s+x,0);check("sparse holes",naive,guard(false)==="separate"?sparse.map(x=>x===undefined?99:x).reduce((s,x)=>s+x,0):naive,4);
let parity=0;for(let i=0;i<1000;i++){let b=a.slice(i,i+100);if(fused(b)!==separate(b))throw Error("parity");parity++}
const samples=[];let sink=0;for(let j=0;j<9;j++){let times={};for(const k of j%2?["fused","separate"]:["separate","fused"]){let t=Date.now();for(let i=0;i<20;i++)sink+=(k==="fused"?fused:separate)(a);times[k]=Date.now()-t}samples.push(times)}
return {checks,parity,samples,sink,intermediateElements:{separate:a.length+a.filter(x=>(x*3+1)%2===0).length,fused:0},scope:"dense pure integer pipeline; logical intermediate element count not heap; coarse wall time; guards illustrative, not integrated generic optimizer"}}

console.log(JSON.stringify(run()));

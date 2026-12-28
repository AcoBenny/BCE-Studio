function run(){
const base=Array.from({length:4096},(_,i)=>i), snapshots=[base], deltas=[];
for(let i=0;i<128;i++){let p=(i*97)%4096,v=-i-1;deltas.push([p,v]);let a=snapshots.at(-1).slice();a[p]=v;snapshots.push(a)}
function restore(n){if(!Number.isInteger(n)||n<0||n>deltas.length)throw Error("generation");let a=base.slice();for(let i=0;i<n;i++){let [p,v]=deltas[i];a[p]=v}return a}
let parity=0;for(let i=0;i<129;i++){if(JSON.stringify(restore(i))!==JSON.stringify(snapshots[i]))throw Error("parity");parity+=4096}
const raw=snapshots.map(x=>JSON.stringify(x)), packed=JSON.stringify({base,deltas});let sink=0,samples=[];
for(let j=0;j<7;j++){let t={};for(const k of j%2?["delta","raw"]:["raw","delta"]){let s=Date.now();for(let i=0;i<500;i++){let n=i%129;let a=k==="raw"?JSON.parse(raw[n]):restore(n);sink+=a[0]}t[k]=Date.now()-s}samples.push(t)}
return {parity,rawBytes:JSON.stringify(snapshots).length,deltaBytes:packed.length,samples,sink,scope:"in-memory parsed deltas vs raw JSON parse; no hash, disk or independent oracle; asymmetric decode costs"}
}
console.log(JSON.stringify(run()));

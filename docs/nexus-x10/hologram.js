function run(){
const n=10000,rule=i=>3*i+7,raw=Array.from({length:n},(_,i)=>rule(i)+(i%997===0?1:0));
const encode=a=>{const exceptions={};a.forEach((v,i)=>{if(v!==rule(i))exceptions[i]=v});const r={version:1,n:a.length,exceptions};return JSON.stringify(r).length<JSON.stringify(a).length?{mode:"rule",...r}:{mode:"raw",a}};
const get=(r,i)=>{if(!Number.isInteger(i)||i<0||i>=(r.mode==="raw"?r.a.length:r.n))throw Error("index");if(r.mode==="raw")return r.a[i];if(r.version!==1)throw Error("version");return r.exceptions[i]??rule(i)};
const r=encode(raw),checks=[];function attack(name,bad,good,want){if(bad===want||good!==want)throw Error(name);checks.push({name,bad,good,want})}
attack("exception lost",rule(0),get(r,0),raw[0]);
const noisy=Array.from({length:n},(_,i)=>Math.imul(i+1,2654435761)>>>0);
attack("expansion", "rule",encode(noisy).mode,"raw");
let rejected=false;try{get({...r,version:2},0)}catch{rejected=true}attack("version mismatch",false,rejected,true);
let parity=0;for(let i=0;i<n;i++){if(get(r,i)!==raw[i])throw Error("parity");parity++}
const samples=[];let sink=0;for(let j=0;j<7;j++){let t=Date.now();for(let i=0;i<100000;i++)sink+=raw[(i*997)%n];let a=Date.now()-t;t=Date.now();for(let i=0;i<100000;i++)sink+=get(r,(i*997)%n);samples.push([a,Date.now()-t])}
return {checks,parity,rawBytes:JSON.stringify(raw).length,encodedBytes:JSON.stringify(r).length,noisyBytes:JSON.stringify(noisy).length,noisyEncodedBytes:JSON.stringify(encode(noisy)).length,samples,sink,scope:"ASCII JSON bytes; fixed known affine rule, not learned; coarse Date.now timing"}}

console.log(JSON.stringify(run()));

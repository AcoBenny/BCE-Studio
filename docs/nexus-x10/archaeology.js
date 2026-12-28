function run(){
const fit=a=>{let best=null;for(let i=0;i<Math.min(a.length-1,16);i++){let m=a[i+1]-a[i],b=a[i]-m*i;let errors=a.reduce((s,v,j)=>s+(v!==m*j+b),0);if(!best||errors<best.errors)best={m,b,errors}}return best};
const predict=(r,i)=>r.m*i+r.b;
const learn=(a,validation)=>{let r=fit(a);if(validation.some(([i,v])=>predict(r,i)!==v))return null;return r};
const train=Array.from({length:64},(_,i)=>17*i-23);train[0]=999;const valid=Array.from({length:32},(_,j)=>[64+j,17*(64+j)-23]);
const checks=[];function attack(name,bad,good,want){if(bad===want||good!==want)throw Error(name);checks.push({name,bad,good,want})}
let naive={m:train[1]-train[0],b:train[0]},r=learn(train,valid);attack("outlier first pair",predict(naive,64),predict(r,64),valid[0][1]);
let shifted=valid.map(([i,v])=>[i,v+1]);attack("distribution shift",!!fit(train),!!learn(train,shifted),false);
let noise=Array.from({length:64},(_,i)=>Math.imul(i+1,2654435761)>>>0);attack("unsupported data",!!fit(noise),!!learn(noise,valid),false);
let parity=0;for(let i=96;i<10096;i++){if(predict(r,i)!==17*i-23)throw Error("parity");parity++}
const data=Array.from({length:10000},(_,i)=>17*i-23);data[0]=999;const packed={version:1,n:data.length,m:r.m,b:r.b,exceptions:{0:999}};for(let i=0;i<data.length;i++)if((packed.exceptions[i]??predict(packed,i))!==data[i])throw Error("decode");
const samples=[];for(let j=0;j<7;j++){let t=Date.now();for(let i=0;i<1000;i++)learn(train,valid);samples.push(Date.now()-t)}
return {checks,rule:r,parity,rawBytes:JSON.stringify(data).length,packedBytes:JSON.stringify(packed).length,learn1000ms:samples,scope:"bounded affine candidate family; deterministic synthetic data; validation distinct from heldout; decoder excluded from bytes"}}

console.log(JSON.stringify(run()));

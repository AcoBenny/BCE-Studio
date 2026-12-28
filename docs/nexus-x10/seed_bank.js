function run(){
const recipe={version:1,n:100000,seed:123};function generate(r){if(r.version!==1||!Number.isInteger(r.n)||r.n<0||r.n>100000||!Number.isInteger(r.seed)||r.seed<0||r.seed>4294967295)throw Error("recipe");let x=r.seed;const a=[];for(let i=0;i<r.n;i++){x=(Math.imul(x,1664525)+1013904223)>>>0;a.push(x)}return a}
const original=generate(recipe),raw=JSON.stringify(original),packed=JSON.stringify(recipe);
const checks=[];function reject(r){try{generate(r);return false}catch{return true}}
for(const [name,r] of [["version",{...recipe,version:2}],["expansion",{...recipe,n:100001}],["seed domain",{...recipe,seed:-1}]]){if(!reject(r))throw Error(name);checks.push({name,rejected:true})}
const samples=[];let sink=0;for(let j=0;j<9;j++){let t={};for(const k of j%2?["seed","raw"]:["raw","seed"]){const start=Date.now();for(let i=0;i<20;i++){const a=k==="seed"?generate(JSON.parse(packed)):JSON.parse(raw);sink+=a[99999]}t[k]=Date.now()-start}samples.push(t)}
const regenerated=generate(JSON.parse(packed));if(!original.every((v,i)=>v===regenerated[i]))throw Error("parity");return {rawBytes:raw.length,seedBytes:packed.length,parity:original.length,checks,samples,sink,scope:"ASCII JSON; same generator oracle, no disk, cryptographic integrity, compiler or discovery; decoder excluded; three input guards not full adversarial cycles"}
}

console.log(JSON.stringify(run()));

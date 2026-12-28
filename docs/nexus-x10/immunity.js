function run(){
const oracle=a=>a.reduce((s,x)=>s+BigInt(x),0n);
const mutants=[a=>BigInt(a.reduce((s,x)=>s+x,0)),a=>a.reduce((s,x)=>s+BigInt(Math.abs(x)),0n),a=>a.slice(1).reduce((s,x)=>s+BigInt(x),0n)];
const tests=[[0,Number.MAX_SAFE_INTEGER,2],[0,-3,1],[7,0]];
const antibodies=[];let survivors=mutants.slice(),cycles=[];
for(const a of tests){const before=survivors.length;const killed=survivors.filter(f=>f(a)!==oracle(a));if(!killed.length)throw Error("no counterexample");antibodies.push(a);survivors=survivors.filter(f=>antibodies.every(t=>f(t)===oracle(t)));cycles.push({input:a,before,after:survivors.length})}
const fixed=a=>{let s=0n;for(let i=a.length-1;i>=0;i--)s+=BigInt(a[i]);return s};let parity=0;for(let i=0;i<1000;i++){let a=[i-500,i*3,Number.MAX_SAFE_INTEGER];if(fixed(a)!==oracle(a))throw Error("parity");parity++}
const vaccine=f=>antibodies.every(a=>f(a)===oracle(a));const samples=[];let sink=0;for(let j=0;j<7;j++){let t=Date.now();for(let i=0;i<10000;i++)sink+=Number(vaccine(fixed));samples.push(Date.now()-t)}
return {cycles,parity,samples,sink,scope:"three sequential counterexample admission cycles on one sum family; reverse accumulation versus forward BigInt oracle; no independent QA, persistence, automatic synthesis or cross-family transfer"}
}
console.log(JSON.stringify(run()));

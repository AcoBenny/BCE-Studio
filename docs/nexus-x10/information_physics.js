function run(){
const n=65536;let seed=123;const noise=Array.from({length:n},()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed>>>24});const structured=Array.from({length:n},(_,i)=>Math.floor(i/256)%256);
function encode(a){let runs=[];for(const x of a){let r=runs.at(-1);if(r&&r[0]===x)r[1]++;else runs.push([x,1])}let raw=JSON.stringify({kind:"raw",a}),rle=JSON.stringify({kind:"rle",runs});return rle.length<raw.length?rle:raw}
function decode(s){let o=JSON.parse(s);if(o.kind==="raw")return o.a;if(o.kind!=="rle")throw Error("kind");let a=[];for(const [v,k] of o.runs){if(!Number.isInteger(k)||k<1||a.length+k>n)throw Error("limit");for(let j=0;j<k;j++)a.push(v)}return a}
const results=[];for(const a of [structured,noise]){let raw=JSON.stringify({kind:"raw",a}),packed=encode(a);if(JSON.stringify(decode(packed))!==JSON.stringify(a))throw Error("parity");let samples=[];for(let j=0;j<7;j++){let t={};for(const k of j%2?["packed","raw"]:["raw","packed"]){let s=Date.now();for(let i=0;i<20;i++)decode(k==="raw"?raw:packed);t[k]=Date.now()-s}samples.push(t)}results.push({raw:raw.length,packed:packed.length,kind:JSON.parse(packed).kind,samples})}
let rejected=false;try{decode(JSON.stringify({kind:"rle",runs:[[0,n+1]]}))}catch{rejected=true}if(!rejected)throw Error("limit");return {results,parity:2*n,checks:{fallback:results[1].kind==="raw",expansionRejected:rejected},scope:"JSON RLE, deterministic pseudorandom not incompressible, decoder excluded, no SSD or full triple cycles"}
}
console.log(JSON.stringify(run()));

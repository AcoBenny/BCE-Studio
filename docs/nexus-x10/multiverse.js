function run(){
const base=Array.from({length:4096},(_,i)=>i), chunks=[];for(let i=0;i<64;i++)chunks.push(base.slice(i*64,i*64+64));const roots=[chunks.map((_,i)=>i)], raw=[base];
function fork(parent,p,v){if(!Number.isInteger(parent)||!roots[parent]||!Number.isInteger(p)||p<0||p>=4096)throw Error("domain");let r=roots[parent].slice(),c=chunks[r[p>>6]].slice();c[p%64]=v;r[p>>6]=chunks.length;chunks.push(c);roots.push(r);let a=raw[parent].slice();a[p]=v;raw.push(a)}
for(let i=0;i<128;i++)fork(Math.floor(i/2),(i*97)%4096,-i-1);
const full=JSON.stringify(raw),shared=JSON.stringify({chunks,roots});function decode(s,k){const o=JSON.parse(s);return k==="full"?o:o.roots.map(r=>r.flatMap(i=>o.chunks[i]))}
let parity=0;const restored=decode(shared,"shared");for(let i=0;i<raw.length;i++)for(let j=0;j<4096;j++){if(raw[i][j]!==restored[i][j])throw Error("parity");parity++}
const checks=[];function check(n,b,g,w){if(b===w||g!==w)throw Error(n);checks.push({n,b,g,w})}
let alias=[1,2],bad=alias;bad[0]=9;check("parent mutation",alias[0],raw[0][0],0);
let rejected=false;try{fork(999,0,1)}catch{rejected=true}check("missing parent",false,rejected,true);
rejected=false;try{fork(0,4096,1)}catch{rejected=true}check("invalid offset",false,rejected,true);
const samples=[];let sink=0;for(let j=0;j<7;j++){let t={};for(const k of j%2?["shared","full"]:["full","shared"]){let s=Date.now();for(let i=0;i<3;i++){let a=decode(k==="full"?full:shared,k);sink+=a[128][0]}t[k]=Date.now()-s}samples.push(t)}
return {parity,fullBytes:full.length,sharedBytes:shared.length,chunks:chunks.length,samples,checks,sink,scope:"both parse entire JSON and materialize all generations; no cryptographic Merkle, SSD, parallel evolution or adaptive selection; three scoped guards, not full cycles"}
}
console.log(JSON.stringify(run()));

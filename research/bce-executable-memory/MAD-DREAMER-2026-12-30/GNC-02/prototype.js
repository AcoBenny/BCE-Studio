// GNC-02 synthetic overlay, node or JS runtime
function run(){
let seed=42;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
const W=Float64Array.from({length:4096},()=>rand()),out=[];
for(const b of [2,4,8,16,32]){
const T=(64/b)**2, tiles=[],R=new Float64Array(4096);
for(let y=0;y<64;y+=b)for(let x=0;x<64;x+=b){tiles.push([y,x]);for(let i=0;i<b;i++)for(let j=0;j<b;j++)R[(y+i)*64+x+j]=W[(y+i)*64+x+j]}
const cap=Math.max(1,Math.floor(1024/(b*b))),groups=4;
for(const mode of ["dense","structured","uniform"]){
const traces=Array.from({length:400},(_,i)=>{const c=i%groups;return {c,ids:mode==="dense"?Array.from({length:T},(_,j)=>j):Array.from(new Set(Array.from({length:Math.min(T,cap)},()=>mode==="structured"?(c+4*Math.floor(rand()*Math.ceil(T/4)))%T:Math.floor(rand()*T))))}});
const freq=Array.from({length:groups},()=>Array(T).fill(0)),global=Array(T).fill(0);
for(const t of traces.slice(0,200))for(const id of t.ids){freq[t.c][id]++;global[id]++}
const top=a=>a.map((v,i)=>i).sort((i,j)=>a[j]-a[i]||i-j).slice(0,cap);
const atlas=freq.map(top),staticIds=top(global);
for(const method of ["contiguous","LRU","sequential","clustering","GNC"]){
let cache=[],hits=0,total=0,extra=0;const start=Date.now();
for(const t of traces.slice(200)){
const p=method==="GNC"?atlas[t.c]:method==="clustering"?staticIds:method==="contiguous"?Array.from({length:cap},(_,i)=>i):method==="sequential"?Array.from({length:cap},(_,i)=>((cache[0]??-1)+1+i)%T):cache;
const set=new Set(p);for(const id of t.ids){total++;hits+=Number(set.has(id))}
if(method!=="LRU")extra+=p.filter(id=>!t.ids.includes(id)).length;
for(const id of t.ids){cache=cache.filter(x=>x!==id);cache.unshift(id);cache.length=Math.min(cache.length,cap)}
}
out.push({b,mode,method,cap,exact:R.every((v,i)=>Object.is(v,W[i])),hit:hits/total,extra,ms:Date.now()-start,atlasBytes:method==="GNC"?T*8+groups*cap*4:0});
}
}
}return out}

console.log(JSON.stringify(run(),null,2));

function run(){
const N=4096, graph=Array.from({length:N},(_,i)=>i%64===0?[]:[i-1]);function work(x){for(let j=0;j<100;j++)x=Math.imul(x^j,16777619)>>>0;return x}
function full(target){let a=[];for(let i=0;i<N;i++)a[i]=work(i+(graph[i].length?a[i-1]:0));return a[target]}
function selective(target){let m=new Map();function visit(i){if(!m.has(i))m.set(i,work(i+graph[i].reduce((s,p)=>s+visit(p),0)));return m.get(i)}return [visit(target),m.size]}
function horizon(a,t,budget){let s=0;for(let i=0;i<a.length&&i<budget;i++){s+=a[i];if(s>=t)return {status:"yes",n:i+1};if(s+(a.length-i-1)*9<t)return {status:"no",n:i+1}}return {status:"unknown",n:Math.min(a.length,budget)}}
let parity=0,nodes=0;for(let i=0;i<256;i++){let t=(i*97)%N,[v,n]=selective(t);if(v!==full(t))throw Error("gravity");nodes+=n;parity++}
const checks=[];for(const [a,t,b,w] of [[[9,0,0],9,3,"yes"],[[0,0,0],28,3,"no"],[[0,9,9],10,1,"unknown"]]){let r=horizon(a,t,b);if(r.status!==w)throw Error("horizon");checks.push(r)}
let samples=[],sink=0;for(let j=0;j<7;j++){let t={};for(const k of j%2?["selective","full"]:["full","selective"]){let s=Date.now();for(let i=0;i<128;i++){let q=i*31%N;sink+=k==="full"?full(q):selective(q)[0]}t[k]=Date.now()-s}samples.push(t)}
return {parity,nodes,fullNodes:256*N,checks,samples,sink,scope:"fixed acyclic graph, nonnegative digits precondition not enforced, no hardware calibration or neural escalation; three scoped horizon cases not full adversarial cycles"}
}
console.log(JSON.stringify(run()));

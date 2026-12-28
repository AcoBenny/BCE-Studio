function run(){
const gcd=(a,b)=>{let c=0;while(b){[a,b]=[b,a%b];c++}return [a,c]};
const sub=(a,b)=>{let c=0;while(a!==b){if(a>b)a-=b;else b-=a;c++}return [a,c]};
const tasks=Array.from({length:600},(_,i)=>i<300?[1000+i,1]:[1000+i,1000+i]);
const costs=tasks.map(([a,b])=>[gcd(a,b),sub(a,b)]);
if(costs.some(r=>r[0][0]!==r[1][0]))throw Error("parity");
function route(window,explore,fee){let hist=[[],[]],total=0,choices=[0,0],errors=0;for(let i=0;i<tasks.length;i++){let arm=i<2?i:explore&&i%10===0?Math.floor(i/10)%2:hist[0].reduce((a,b)=>a+b,0)/hist[0].length<=hist[1].reduce((a,b)=>a+b,0)/hist[1].length?0:1;let [v,c]=costs[i][arm];errors+=Number(v!==costs[i][0][0]);total+=c+fee;choices[arm]++;hist[arm].push(c);if(hist[arm].length>window)hist[arm].shift()}return {total,choices,errors}}
const fixed=[0,1].map(a=>costs.reduce((s,r)=>s+r[a][1],0)),oracle=costs.reduce((s,r)=>s+Math.min(r[0][1],r[1][1]),0);
const variants={locked:route(600,false,0),exploring:route(600,true,0),window:route(8,true,0),fee:route(8,true,2)};
const guarded=tasks.map(([a,b])=>a===b?[a,0]:gcd(a,b));const guardCost=guarded.reduce((s,r)=>s+r[1]+1,0);if(guarded.some((r,i)=>r[0]!==costs[i][0][0]))throw Error("guard");
return {fixed,oracle,variants,guardCost,parity:tasks.length,scope:"actual GCD algorithms; loop counts not equivalent CPU time; routing fee modeled; oracle hindsight; no timing benchmark"}}

console.log(JSON.stringify(run()));

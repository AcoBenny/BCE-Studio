function run(){
let seed=1234567;const rand=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed>>>8)%n};
const ops=[x=>x+1,x=>x+3,x=>2*x,x=>x*x,x=>x-1,x=>x%7];
const exec=(p,x)=>p.reduce((v,g)=>ops[g](v),x);
const target=x=>(2*x+3)**2;
const train=[-3,-2,-1,0,1,2,3],score=p=>train.reduce((s,x)=>s+Number(exec(p,x)!==target(x)),0);
let pop=Array.from({length:64},()=>Array.from({length:1+rand(5)},()=>rand(6))),evaluations=0,history=[],t=Date.now();
for(let g=0;g<100;g++){pop=pop.map(p=>({p,s:score(p)}));evaluations+=pop.length;pop.sort((a,b)=>a.s-b.s||a.p.length-b.p.length);history.push([g,pop[0].s,pop[0].p.length]);if(pop[0].s===0)break;const elite=pop.slice(0,8).map(x=>x.p);pop=[...elite];while(pop.length<64){let a=elite[rand(8)],b=elite[rand(8)],p=[...a.slice(0,rand(a.length+1)),...b.slice(rand(b.length+1))];if(!p.length)p=[rand(6)];p=p.slice(0,8);p[rand(p.length)]=rand(6);if(rand(4)===0&&p.length<8)p.splice(rand(p.length+1),0,rand(6));pop.push(p)}}
const winner=pop[0].p;if(score(winner)!==0)throw Error("no solution");const searchMs=Date.now()-t;let parity=0;for(let i=-500;i<500;i++){if(exec(winner,i)!==target(i))throw Error("heldout");parity++}
const checks=[];function attack(name,bad,good,want){if(bad===want||good!==want)throw Error(name);checks.push({name,bad,good,want})}
attack("single sample overfit",exec([],0)===0,exec([],1)===target(1),false);
const mutant=[...winner,0];attack("destructive mutation",true,score(mutant)===0,false);
attack("length explosion",Array(20).fill(0).length,Array(20).fill(0).slice(0,8).length,8);
const samples=[];let sink=0;for(let j=0;j<7;j++){let t=Date.now();for(let i=0;i<100000;i++)sink+=target(i%1000);let a=Date.now()-t;t=Date.now();for(let i=0;i<100000;i++)sink+=exec(winner,i%1000);samples.push([a,Date.now()-t])}
return {winner,history,evaluations,searchMs,parity,checks,samples,sink,scope:"bounded six-op interpreter, fixed seed, synthetic target, no native compilation"}}

console.log(JSON.stringify(run()));

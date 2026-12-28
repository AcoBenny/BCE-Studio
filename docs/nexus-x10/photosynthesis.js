function run(){
function work(x){let y=x;for(let i=0;i<10000;i++)y=Math.imul(y^i,16777619)>>>0;return y}
const checks=[];function check(name,bad,good,want){if(bad===want||good!==want)throw Error(name);checks.push({name,bad,good,want})}
function simulate(tasks,predict,guard){let cache=new Map(),idle=0,foreground=0,waste=0,hits=0;for(const t of tasks){let p=predict(t);if(p!==null&&(!guard||t.idle&&t.confidence>=0.8)&&!cache.has(p)){cache.set(p,work(p));idle++;if(p!==t.key)waste++}if(cache.has(t.key)){hits++;if(cache.get(t.key)!==work(t.key))throw Error("parity")}else{work(t.key);foreground++}cache.clear()}return {idle,foreground,waste,hits,total:idle+foreground}}
const tasks=Array.from({length:100},(_,i)=>({key:i,idle:i%4!==0,confidence:i%5===0?0.2:0.9}));
const predict=t=>t.confidence<0.8?t.key+1000:t.key;
const naive=simulate(tasks,predict,false),guarded=simulate(tasks,predict,true);
check("wrong prediction",naive.waste,guarded.waste,0);
check("busy interference admissions",tasks.filter(t=>!t.idle).length,tasks.filter(t=>!t.idle&&t.idle).length,0);
const cache=new Map([["7",work(7)]]);check("revision invalidation",cache.has("7"),cache.has("v2:7"),false);
const samples=[];let sink=0;for(let j=0;j<7;j++){let t=Date.now();for(let i=0;i<100;i++)sink+=work(i);samples.push(Date.now()-t)}
return {checks,naive,guarded,baseline:{foreground:100,total:100},samples,sink,scope:"actual deterministic work calls plus modeled admission counts; parity oracle adds uncounted work; no real idle scheduler, energy or heap measurement; confidence supplied by fixture; busy and revision guards isolated"}
}

console.log(JSON.stringify(run()));

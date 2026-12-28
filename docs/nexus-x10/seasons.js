function run(){
function work(k){let x=k;for(let i=0;i<2000;i++)x=Math.imul(x^i,16777619)>>>0;return x}
const traces={shift:Array.from({length:600},(_,i)=>Math.floor(i/200)*8+i%4),scan:Array.from({length:600},(_,i)=>i%5===0?100+i:i%4),stable:Array.from({length:600},(_,i)=>i%4)};
function trial(trace,mode){let hot=new Map(),cold=new Map(),hits=0,restores=0,builds=0,writes=0,peak=0;for(let i=0;i<trace.length;i++){let k=trace[i],v;if(hot.has(k)){hits++;v=hot.get(k);if(mode!=="fifo"){hot.delete(k);hot.set(k,v)}}else{if(cold.has(k)){restores++;v=JSON.parse(cold.get(k));cold.delete(k)}else{builds++;v=work(k)}if(hot.size===4){let victim=hot.keys().next().value;if(mode==="season"){cold.set(victim,JSON.stringify(hot.get(victim)));writes++;if(cold.size>8)cold.delete(cold.keys().next().value)}hot.delete(victim)}hot.set(k,v)}if(v!==work(k))throw Error("parity");peak=Math.max(peak,cold.size)}return {hits,restores,builds,writes,peak,modeledCost:builds*100+restores*10+writes*5+hits}}
const results={};for(const [k,t] of Object.entries(traces)){results[k]={};for(const m of ["fifo","lru","season"])results[k][m]=trial(t,m)}
const checks=[];function check(n,b,g,w){if(b===w||g!==w)throw Error(n);checks.push({n,b,g,w})}
check("bounded archive",trial(Array.from({length:40},(_,i)=>i),"season").peak+1,trial(Array.from({length:40},(_,i)=>i),"season").peak,8);
const old=JSON.stringify({version:1,value:work(3)});check("revision",JSON.parse(old).value,JSON.parse(old).version===2?JSON.parse(old).value:null,null);
const corrupted='{"version":2,"value":0}';check("corruption",JSON.parse(corrupted).value,JSON.parse(corrupted).value===work(3)?0:null,null);
return {results,checks,scope:"executed JS fixture; archive in memory JSON, not SSD; costs hypothetical, oracle work excluded; guards isolated; no compression or real latency"}
}

console.log(JSON.stringify(run()));

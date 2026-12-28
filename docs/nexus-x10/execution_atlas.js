function run(){
function replay(trace,predict,cap){let cache=new Map(),history=new Map(),prev=null,miss=0,loads=0,waste=0,peak=0,correct=0,attempt=0;function load(k,spec){if(cache.has(k))return;loads++;if(cache.size===cap){let first=cache.keys().next().value;if(cache.get(first))waste++;cache.delete(first)}cache.set(k,spec);peak=Math.max(peak,cache.size)}
for(const [rev,id] of trace){let k=rev+":"+id;if(predict&&prev!==null&&history.has(prev)){let p=history.get(prev);if(p.startsWith(rev+":")&&!cache.has(p)&&cache.size<cap){attempt++;if(p===k)correct++;load(p,true)}}if(!cache.has(k)){miss++;load(k,false)}cache.delete(k);cache.set(k,false);if(prev!==null)history.set(prev,k);prev=k;if(cache.size>cap)throw Error("cap")}
return {miss,loads,waste,peak,correct,attempt}}
let traces={cycle:Array.from({length:2000},(_,i)=>[0,i%8]),shift:Array.from({length:2000},(_,i)=>[Math.floor(i/500),i%8]),local:Array.from({length:2000},(_,i)=>[0,i%3])};let results={};for(const [k,t] of Object.entries(traces))results[k]={lru:replay(t,false,4),atlas:replay(t,true,4)};
return {results,scope:"synthetic residency replay, prefetch only into spare slots, no transfer overlap or SSD, no model output test, history unbounded, no full adversarial cycles"}
}
console.log(JSON.stringify(run()));

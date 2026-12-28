function run(){const tests=[];function attack(name,bad,good,want){if(bad===want||good!==want)throw Error(name);tests.push({name,bad,good,want})}
const cache=new Map();const get=(key,fn)=>{if(!cache.has(key))cache.set(key,fn());return cache.get(key)};
get("cell",()=>2);attack("dependency revision",get("cell",()=>3),get("cell:v2",()=>3),3);
const key=(op,inputs,effects)=>JSON.stringify([op,inputs,effects]);get(key("read",[],["fs:A"]),()=>4);attack("effect identity",get(key("read",[],["fs:A"]),()=>5),get(key("read",[],["fs:B"]),()=>5),5);
const slots=[{generation:1,value:7}];const handle={index:0,generation:1};slots[0]={generation:2,value:9};attack("stale handle",slots[handle.index].value,slots[handle.index].generation===handle.generation?slots[handle.index].value:null,null);
return {tests,scope:"JS semantic fixtures inspired by Blood; neither Blood compiler executed"}}
console.log(JSON.stringify(run(),null,2));

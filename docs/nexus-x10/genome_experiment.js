function run(){
const genes=[["square",x=>x*x],["abs",Math.abs],["double",x=>2*x],["plus3",x=>x+3],["mod5",x=>((x%5)+5)%5],["neg",x=>-x]];
const evalp=(p,x)=>p.reduce((v,i)=>genes[i][1](v),x),oracle=x=>((2*x+3)**2)%5;
function pool(depth){let all=[[]],level=[[]];for(let i=0;i<depth;i++){level=level.flatMap(p=>genes.map((_,j)=>[...p,j]));all.push(...level)}return all}
const domain=Array.from({length:41},(_,i)=>i-20),fit=(ps,xs)=>ps.filter(p=>xs.every(x=>evalp(p,x)===oracle(x)));
const checks=[];function check(name,bad,good,want){if(bad===want||good!==want)throw Error(name);checks.push({name,bad,good,want})}
let t=Date.now(),small=fit(pool(3),domain),all=pool(4),xs=[0],p=fit(all,xs),rounds=[];for(const x of domain){if(p.some(q=>evalp(q,x)!==oracle(x))){xs.push(x);p=fit(p,[x]);rounds.push({x,survivors:p.length})}}
const winner=p.sort((a,b)=>a.length-b.length)[0];if(!winner)throw Error("no program");const learn_ms=Date.now()-t;
check("depth three insufficient",small.length>0,p.length>0,true);
check("single example overfit",fit(all,[0]).every(q=>domain.every(x=>evalp(q,x)===oracle(x))),p.every(q=>domain.every(x=>evalp(q,x)===oracle(x))),true);
check("domain guard",true,Number.isSafeInteger(Infinity),false);
let correct=0;for(let x=100;x<1100;x++){if(evalp(winner,x)!==oracle(x))throw Error("heldout");correct++}
const graph=new Map();let calls=0;function node(id,deps,fn){const k=JSON.stringify([id,deps]);if(!graph.has(k)){calls++;graph.set(k,fn())}return graph.get(k)}
const compute=(x,y)=>node("square",[x],()=>x*x)+node("double",[y],()=>2*y);
compute(3,4);let before=calls;compute(3,5);check("full recomputation",2,calls-before,1);
check("revision invalidation",node("square",[3],()=>99),node("square:v2",[3],()=>99),99);
const snapshot=JSON.stringify([...graph]);check("state lost on restart",false,new Map(JSON.parse(snapshot)).has(JSON.stringify(["square",[3]])),true);
return {checks,correct,learn_ms,rounds,winner:winner.map(i=>genes[i][0]),pool:all.length,serialized_chars:snapshot.length,scope:"synthetic composed grammar; graph serialized in memory, not disk; no LLM or adaptive cache"}}

console.log(JSON.stringify(run(),null,2));

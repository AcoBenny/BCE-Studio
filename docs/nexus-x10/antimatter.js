function run(){
const checks=[];function attack(name,bad,good,want){if(bad===want||good!==want)throw Error(name);checks.push({name,bad,good,want})}
function simplify(a,b,domain){return domain==="integer"&&a===b?0n:null}
attack("integer cancellation",null,String(simplify("x","x","integer")),"0");
attack("IEEE infinity cancellation",0,Number.isNaN(Infinity-Infinity),true);
let calls=0;const read=()=>++calls;const actual=read()-read();attack("effectful cancellation",0,actual,-1);
let parity=0;for(let i=-500;i<500;i++){let x=BigInt(i);if(x-x!==simplify("x","x","integer"))throw Error("parity");parity++}
return {checks,parity,scope:"pure exact integer cancellation; no general optimizer"}}

console.log(JSON.stringify(run()));

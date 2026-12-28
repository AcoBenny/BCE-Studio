function run(){
const checks=[];function attack(name,bad,good,want){if(bad===want||good!==want)throw Error(name);checks.push({name,bad,good,want})}
function norm(e){if(typeof e==="number"){if(!Number.isSafeInteger(e))throw Error("domain");return ["n",String(e)]}if(e[0]==="x")return ["x"];let a=norm(e[1]),b=norm(e[2]);if(e[0]==="add"&&JSON.stringify(a)===JSON.stringify(b))return ["mul",["n","2"],a].sort((x,y)=>0);if(!["add","mul"].includes(e[0]))throw Error("op");return [e[0],...[a,b].sort((x,y)=>JSON.stringify(x).localeCompare(JSON.stringify(y)))]}
const x=["x"];const a=["add",x,x],b=["mul",2,x];const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
attack("commutation",same(["add",x,3],["add",3,x]),same(norm(["add",x,3]),norm(["add",3,x])),true);
attack("double normalization",same(a,b),same(norm(a),norm(b)),true);
attack("unsafe float",true,(()=>{try{norm(1.5);return true}catch{return false}})(),false);
function evaln(e,x){if(e[0]==="x")return x;if(e[0]==="n")return BigInt(e[1]);let a=evaln(e[1],x),b=evaln(e[2],x);return e[0]==="add"?a+b:a*b}
for(let i=-500;i<500;i++)if(evaln(norm(a),BigInt(i))!==evaln(norm(b),BigInt(i)))throw Error("parity");
return {checks,parity:1000,scope:"in-memory integer normalization only"}}

console.log(JSON.stringify(run()));

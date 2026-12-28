function run(){
const checks=[];function attack(name,before,after,expected){if(JSON.stringify(before)===JSON.stringify(expected)||JSON.stringify(after)!==JSON.stringify(expected))throw Error(name);checks.push({name,before,after,expected})}
const candidates=[];for(let a=-4;a<=4;a++)for(let b=-8;b<=8;b++)candidates.push({a,b});
const fit=examples=>candidates.filter(({a,b})=>examples.every(([x,y])=>a*x+b===y));
const predict=(rules,x)=>{if(!Number.isSafeInteger(x)||Math.abs(x)>10000||rules.length!==1)return null;return rules[0].a*x+rules[0].b};
const ambiguous=fit([[0,3]]);attack("ambiguous induction",ambiguous[0].a*5+ambiguous[0].b,predict(ambiguous,5),null);
const learned=fit([[0,3],[1,5],[2,7]]);attack("nonlinear counterexample",predict(learned,3),predict(fit([[0,3],[1,5],[2,7],[3,12]]),3),null);
attack("domain escape",learned[0].a*10001+learned[0].b,predict(learned,10001),null);
let correct=0;for(let x=-500;x<500;x++){if(predict(learned,x)!==2*x+3)throw Error("heldout");correct++}
const graph=new Map();const calc=(x,y)=>{const k=JSON.stringify([x,y]);if(!graph.has(k))graph.set(k,x*x+y);return graph.get(k)};
attack("fragment dependency omission",calc(2,3),calc(2,4),8);
const oldKey=JSON.stringify(["v1",2,3]),newKey=JSON.stringify(["v2",2,3]);attack("operator revision",true,oldKey===newKey,false);
attack("mutable result alias",(()=>{const a=[1];const b=a;b[0]=9;return a[0]})(),(()=>{const a=[1];const b=a.slice();b[0]=9;return a[0]})(),1);
const route=(r)=>r.known&&r.valid?"PROGRAM":r.model?"MODEL":"HOLD";
attack("unknown route","PROGRAM",route({known:false,valid:false,model:true}),"MODEL");
attack("missing model","MODEL",route({known:false,model:false}),"HOLD");
attack("invalid learned rule","PROGRAM",route({known:true,valid:false,model:true}),"MODEL");
return {checks,heldout:correct,rule:learned,scope:"bounded affine grammar; teacher synthetic; no LLM, no generalization outside declared affine domain; graph and router fixtures only"};
}
console.log(JSON.stringify(run(),null,2));

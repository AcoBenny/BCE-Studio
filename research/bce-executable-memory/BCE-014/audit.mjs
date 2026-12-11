// BCE-014: pure evidence checker, no network/CI. Same audit function executed against archived GitHub logs.
function audit(linux,windows,receipt) {
  const need=(x,msg)=>{if(!x)throw Error(msg)};
  const canon=x=>JSON.stringify(x,(_k,v)=>v&&typeof v==="object"&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
  const same=(a,b)=>canon(a)===canon(b);
  const parse=(log,tag)=>log.split(/\r?\n/).flatMap(line=>{const m=line.match(new RegExp("^\\S+ "+tag+" (\\{.*\\})\\s*$"));return m?[JSON.parse(m[1])]:[]});
  const gcd=(a,b)=>b===0n?(a<0n?-a:a):gcd(b,a%b);
  const frac=(a,b)=>{if(b<0n){a=-a;b=-b}const g=gcd(a,b);return b/g===1n?String(a/g):`${a/g}/${b/g}`};
  const normalize=x=>{if(typeof x!=="string")return x;let m=x.match(/^([+-]?\d+)\/([+-]?\d+)$/);if(m&&BigInt(m[2])!==0n)return frac(BigInt(m[1]),BigInt(m[2]));m=x.match(/^([+-]?)(\d+)(?:\.(\d+))?$/);if(m)return frac(BigInt(m[1]+m[2]+(m[3]||"")),10n**BigInt((m[3]||"").length));return x};
  const sum=xs=>xs.reduce((a,b)=>a+b,0);
  const count=cs=>sum(Object.values(cs));
  const usage=calls=>{need(Array.isArray(calls),"calls missing");return sum(calls.map(c=>{const u=c.usage;need(u&&[u.total_tokens,u.prompt_tokens,u.completion_tokens].every(x=>Number.isSafeInteger(x)&&x>=0)&&u.total_tokens===u.prompt_tokens+u.completion_tokens,"usage invalid");return u.total_tokens}))};
  need(receipt.candidate==="a1d3cc98cf7d3a672a19c64beeb024d507c8df96"&&receipt.run_id===48611653523,"identity");
  const rows=parse(linux,"BCE_TRANSFER_ROW"),learning=parse(linux,"BCE_TRANSFER_LEARN"),summ=parse(linux,"BCE_TRANSFER_SUMMARY");
  need(rows.length===24&&learning.length===2&&summ.length===1,"raw cardinality");
  need(same(rows,receipt.rows)&&same(learning,receipt.learning)&&same(summ[0],receipt.reported_summary),"receipt differs from raw");
  const native={};
  for(const [name,log] of [["linux",linux],["windows",windows]]){
    const b=parse(log,"BCE_BRIDGE_RESULTS"),c=parse(log,"BCE_COMPILER_RESULTS");
    need(b.length===1&&c.length===1&&same(b[0],receipt[name].bridge)&&same(c[0],receipt[name].compiler),"native receipt mismatch "+name);
    need(b[0].engine==="native Rust"&&c[0].engine==="native Rust"&&count(b[0].checks)===127&&count(c[0].checks)===64,"native counts "+name);
    need(/^\S+ BCE_SOURCE_HASHES 96\s*$/m.test(log),"source count "+name);
    const fixtures=log.match(/^\S+ BCE_RECOVERY_SETTLE_FIXTURES 7\/7\s*$/gm)||[];
    need(fixtures.length===2,"fixture runs "+name);
    native[name]={bridge:127,compiler:64,accounting_fixture_runs:fixtures.length,accounting_transitions:parse(log,"BCE_RECOVERY_ACCOUNTING").length};
  }
  const sources=["power-v1","voltage-c0"];
  need(learning.every((x,i)=>x.source===sources[i]&&x.admitted===true&&x.receipt.status==="ADMITTED_FIXTURE"&&x.raw===x.calls[0]?.content&&x.tokens===usage(x.calls)&&x.validation.checks.every(y=>y.actual===y.expected)),"learning admission");
  need(learning[0].receipt.output_sha256===learning[1].receipt.base_sha256,"learning lineage");
  const rule=learning[0].receipt.cell_id,fact=learning[1].receipt.cell_id;
  const cases=[[12,5],[100,7],[0,9],[-3,4],[25,2],[11,3],[17,null],[24,4]];
  const gold=cases.map(([u,r])=>r===null?"UNKNOWN":frac(BigInt(u)*BigInt(u),BigInt(r)));
  const arms=["unlearned_bce","learned_bce","llm_full_context"], seen=new Set(),stats={};
  for(const a of arms)stats[a]={attempted:0,correct:0,verified:0,incorrect_verified:0,tokens:0,latencies:[]};
  for(const x of rows){
    need(arms.includes(x.arm)&&Number.isInteger(x.case)&&x.case>=0&&x.case<8,"case id");
    const key=x.arm+":"+x.case;need(!seen.has(key),"duplicate arm/case");seen.add(key);
    const correct=normalize(x.answer)===gold[x.case];
    need(x.gold===gold[x.case]&&x.normalized===normalize(x.answer)&&x.correct===correct,"answer/gold mismatch");
    need(x.tokens===usage(x.calls)&&Number.isFinite(x.elapsed_ms)&&x.elapsed_ms>=0,"row usage or latency");
    need(typeof x.verified==="boolean"&&Array.isArray(x.proof_ids),"proof shape");
    if(x.arm==="learned_bce"&&x.case!==6)need(x.verified&&correct&&x.proof_ids.includes(rule)&&x.calls.length===0&&(x.case!==7||x.proof_ids.includes(fact)),"missing learned proof");
    if(x.arm!=="llm_full_context")need(x.calls.length===0,"unexpected model call");
    if(x.arm==="llm_full_context")need(!x.verified&&x.calls.length===1,"model baseline");
    if(x.case===6&&x.arm==="learned_bce")need(x.answer==="UNKNOWN"&&!x.verified,"unknown must not count as verified");
    const s=stats[x.arm];s.attempted++;s.correct+=Number(correct);s.verified+=Number(x.verified);s.incorrect_verified+=Number(x.verified&&!correct);s.tokens+=x.tokens;s.latencies.push(x.elapsed_ms);
  }
  for(const [a,s] of Object.entries(stats)){need(s.attempted===8,"missing case");s.latencies.sort((x,y)=>x-y);s.median_ms=(s.latencies[3]+s.latencies[4])/2;delete s.latencies;need(same(s,summ[0].summary[a]),"summary mismatch "+a)}
  const lt=sum(learning.map(x=>usage(x.calls)));need(lt===summ[0].learning_tokens,"learning tokens");
  need(summ[0].complete===true&&same(summ[0].admitted_sources,sources),"completion");
  return {native,stats,learning_tokens:lt,learning_seconds:sum(learning.map(x=>x.elapsed_ms))/1000,learning_plus_query_tokens:lt+stats.learned_bce.tokens,full_context_tokens:stats.llm_full_context.tokens,verified_zero_query_model_calls:stats.learned_bce.verified,scope:"recomputed historical logs; not new native/model run or independent qualification"};
}
export {audit};

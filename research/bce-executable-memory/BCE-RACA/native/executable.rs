//! DEV006: exact, bounded, per-session typed execution plans.
//! Not a solver for general Horn clauses. Eligibility proves uniqueness and
//! absence of relevant global conflicts before any entity-local optimization.
use super::{Engine, Eval, Index, Rule, Term, Atom, R, Map, Set, Demand,
    p, txt, var, atom, bind, opp, guard_type, f, err};
use serde_json::{json, Value};

const MAX_STEPS: usize = 8;
struct Step { predicate: String, rule: Option<Rule> }
struct Plan { steps: Vec<Step>, root: String }

fn visit(ix: &Index, name: &str, active: &mut Set<String>,
         done: &mut Set<String>, steps: &mut Vec<Step>, c: &mut Eval) -> R<Option<String>> {
    c.tick()?;
    if done.contains(name) { return Ok(None); }
    if active.contains(name) { return Ok(Some("recursive dependency".into())); }
    if active.len() + done.len() >= MAX_STEPS { return Ok(Some("plan depth/size".into())); }
    let Some(types) = ix.sc.get(name) else { return Ok(Some("predicate schema".into())); };
    if name.starts_with('!') || types.len()!=2 || types[0]!="obj" || !guard_type(&types[1]) {
        return Ok(Some("not a typed entity quantity".into()));
    }
    if ix.has(&opp(name)) { return Ok(Some("explicit contrary in closure".into())); }
    let rules = ix.rules(name);
    let facts = ix.facts(name);
    if rules.len() > 1 { return Ok(Some("alternative rule derivations".into())); }
    let rule = if let Some(r) = rules.first() {
        c.tick()?;
        // Deliberately conservative: don't discard a stored value or compare it
        // with a derived value. Such snapshots use the exact general evaluator.
        if !facts.is_empty() { return Ok(Some("stored and derived values coexist".into())); }
        if !r.plain || r.h.len()!=3 || !var(&r.h[1]) || !var(&r.h[2])
            || r.h[1]==r.h[2] || r.body.is_empty() || r.body.len()>4
            || r.guards.len()!=1 {
            return Ok(Some("unsupported rule shape".into()));
        }
        let mut inputs=Set::new();
        for a in &r.body {
            c.tick()?;
            if a.len()!=3 || a[1]!=r.h[1] || !var(&a[2]) || a[2]==r.h[1]
                || !inputs.insert(a[2].clone()) {
                return Ok(Some("nonlocal or shared input binding".into()));
            }
        }
        let g=&r.guards[0];
        if g.len()!=6 || p(g)!="calc" || g[5]!=r.h[2] || inputs.contains(&r.h[2])
            || !inputs.contains(&g[3]) || !inputs.contains(&g[4]) {
            return Ok(Some("unsupported guard shape".into()));
        }
        active.insert(name.to_owned());
        for a in &r.body {
            if let Some(reason)=visit(ix,p(a),active,done,steps,c)? { return Ok(Some(reason)); }
        }
        active.remove(name);
        Some(r.clone())
    } else {
        // Global uniqueness matters: original Horn conflicts are checked over
        // the entire relevant closure, even for a bound-entity query.
        let mut entities=Set::new();
        for (_,a) in facts {
            c.tick()?;
            if !entities.insert(a[1].clone()) {
                return Ok(Some("multiple values for an input entity".into()));
            }
        }
        None
    };
    done.insert(name.to_owned());
    steps.push(Step{predicate:name.to_owned(),rule});
    Ok(None)
}
impl Plan {
    fn build(ix:&Index,root:&str,c:&mut Eval)->R<(Option<Self>,Option<String>)>{
        let mut steps=Vec::new();
        let reason=visit(ix,root,&mut Set::new(),&mut Set::new(),&mut steps,c)?;
        if reason.is_some(){return Ok((None,reason));}
        if steps.last().is_none_or(|s|s.rule.is_none()){
            return Ok((None,Some("no executable rule".into())));
        }
        Ok((Some(Self{steps,root:root.into()}),None))
    }
    fn descriptor(&self)->Value {
        json!({"format":"raca-plan-v1","root":self.root,
            "steps":self.steps.iter().map(|s|json!({"predicate":s.predicate,
            "rule":s.rule.as_ref().map(|r|r.id.clone())})).collect::<Vec<_>>()})
    }
    fn execute(&self,ix:&Index,g:&Atom,c:&mut Eval,indexed:bool)->R<Value>{
        c.tick()?;
        let entity=g[1].clone();
        if indexed {
            // Strong classical baseline: same certified slice, native indexed
            // agenda/join, no new rules or alternative evaluator.
            let mut d=Demand::new();
            for step in &self.steps { c.tick()?; d.insert(step.predicate.clone(),entity.clone()); }
            c.horn(ix,g,&d,None)?;
        } else {
            // Topological schedule: each rule can fire at most once per entity.
            // Use existing typed bind, guard calculation and proof insertion.
            let mut values:Map<String,Atom>=Map::new();
            let d=Demand::new();
            for step in &self.steps {
                c.tick()?;
                if let Some(r)=&step.rule {
                    let mut env=Map::new();
                    let mut parents=Vec::new();
                    let mut ready=true;
                    for pat in &r.body {
                        c.tick()?;
                        let Some(a)=values.get(p(pat)) else {ready=false;break;};
                        let Some(next)=bind(pat,a,&env) else {ready=false;break;};
                        env=next;parents.push(a.clone());
                    }
                    if ready {
                        if let Some(a)=r.apply(env,c)? {
                            c.put(a.clone(),r.id.clone(),parents,&d)?;
                            values.insert(step.predicate.clone(),a);
                        }
                    }
                } else if let Some(facts)=ix.first.get(&(step.predicate.clone(),entity.clone())) {
                    c.tick()?;
                    if facts.len()!=1 {return Err("certified uniqueness changed".into());}
                    let (id,a)=&facts[0];
                    c.put(a.clone(),id.clone(),vec![],&d)?;
                    values.insert(step.predicate.clone(),a.clone());
                }
            }
        }
        // Keep native result/proof construction and conflict semantics. Global
        // conflict freedom follows from the certificate, not positive witness alone.
        c.finish(ix,g,"horn")
    }
}
impl Engine {
    pub fn raca_plan_batch(&mut self, goals:&[Value], budget:usize, per_goal:usize,
                           mode:&str, expected:Option<&Value>)->R<Value>{
        self.fresh()?;
        if self.raca.enabled || goals.is_empty() || goals.len()>24
            || !(1..=20_000).contains(&budget) || !(1..=800).contains(&per_goal)
            || !matches!(mode,"plan"|"indexed") {
            return Err("plan request bounds/policy".into());
        }
        let mut compile=Eval::new(budget,false);
        let mut parsed=Vec::new();
        for g in goals {
            compile.tick()?;
            f::validate_cell(&self.schema,&json!({"kind":"rule","head":g,"body":[g],"guards":[]})).map_err(err)?;
            parsed.push(atom(g)?);
        }
        let root=p(&parsed[0]).to_owned();
        let shape=parsed.iter().all(|g|g.len()==3 && p(g)==root && !var(&g[1])
            && matches!(&g[1],Term::Text(_)));
        let (plan,reason)=if shape{Plan::build(&self.ix,&root,&mut compile)?}
            else{(None,Some("unsupported goal shape".into()))};
        let descriptor=plan.as_ref().map(Plan::descriptor);
        if expected.is_some_and(|e|descriptor.as_ref()!=Some(e)){
            return Err("stored plan does not match certified structure".into());
        }
        let mut remaining=budget.checked_sub(compile.work).ok_or("compile work")?;
        let mut results=Vec::new();
        let mut bytes=0usize;
        for (g,v) in parsed.iter().zip(goals) {
            self.fresh()?;
            let limit=per_goal.min(remaining);
            if limit==0{return Err("shared plan budget exhausted".into());}
            let row=if let Some(plan)=&plan{
                let mut c=Eval::new(limit,false);
                plan.execute(&self.ix,g,&mut c,mode=="indexed")?
            }else{
                // Charge one dispatch unit, then pass only residual budget.
                // No retry after any error or partially executed plan.
                if limit<=1{return Err("fallback budget exhausted".into());}
                let mut row=self.query_inner(v,limit-1,false,"auto",false)?;
                let w=row["work"].as_u64().ok_or("fallback work")? as usize;
                row["work"]=json!(w+1);
                row
            };
            let used=row["work"].as_u64().ok_or("work receipt")? as usize;
            if used>limit || row["status"]=="HOLD"{return Err("incomplete plan result".into());}
            remaining=remaining.checked_sub(used).ok_or("shared budget")?;
            bytes+=row.to_string().len();
            if bytes>1_000_000{return Err("plan output cap".into());}
            results.push(row);
        }
        self.fresh()?;
        Ok(json!({"complete":true,"mode":mode,"descriptor":descriptor,
            "fallback_reason":reason,"compiled":plan.is_some(),"compile_work":compile.work,
            "work":budget-remaining,"results":results}))
    }
}

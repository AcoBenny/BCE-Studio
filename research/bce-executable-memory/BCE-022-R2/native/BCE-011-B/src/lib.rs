//! BCE-011-B: trusted local memory, exact indices and transaction events. No solver.
#![forbid(unsafe_code)]
use bce_native_foundation as b;
use rusqlite::{params, Connection, OptionalExtension, TransactionBehavior};
use serde_json::{json, Value};
use std::{collections::{BTreeMap,BTreeSet,VecDeque}, path::Path, time::Duration};
pub type R<T> = Result<T,String>;
fn diag(phase:&str){if matches!(std::env::var("BCE_R2_DIAG").as_deref(),Ok("1")){eprintln!("BCE_R2_PHASE {}",phase);}}

const MAX_BYTES:usize=16*1024*1024;
const MAX_BODY:usize=32768;
type Slot=u16;
type Id=[u8;32];
type Posting=BTreeSet<Slot>;
fn err(e:impl std::fmt::Display)->String{e.to_string()}
fn s(v:&Value)->R<&str>{v.as_str().ok_or_else(||"string".into())}
fn arr(v:&Value)->R<&Vec<Value>>{v.as_array().ok_or_else(||"array".into())}
fn canon(v:&Value)->R<String>{b::canonical(v).map_err(err)}
fn id(v:&Value)->R<String>{b::identity(v).map_err(err)}
fn hex_id(id:&Id)->String{
 const DIGITS:&[u8;16]=b"0123456789abcdef";
 let mut bytes=[0u8;64];for(i,&x)in id.iter().enumerate(){bytes[i*2]=DIGITS[(x>>4)as usize];bytes[i*2+1]=DIGITS[(x&15)as usize];}
 String::from_utf8(bytes.to_vec()).expect("ASCII hex")
}
fn parse_id(x:&str)->R<Id>{if x.len()!=64||!x.bytes().all(|v|v.is_ascii_digit()||(b'a'..=b'f').contains(&v)){return Err("id format".into())}let mut r=[0;32];for i in 0..32{r[i]=u8::from_str_radix(&x[i*2..i*2+2],16).map_err(err)?}Ok(r)}
fn is_var(v:&Value)->bool{v.as_str().is_some_and(|x|x.starts_with('?'))}
fn head(v:&Value)->&Value{if v["kind"]=="fact"{&v["atom"]}else{&v["head"]}}
fn text(v:&Value)->String{v.as_str().map(str::to_owned).unwrap_or_else(||v.to_string())}
fn tags(v:&Value)->BTreeSet<String>{let a=head(v).as_array().expect("validated atom");let mut out=BTreeSet::from([format!("kind:{}",text(&v["kind"])),format!("out:{}",text(&a[0]))]);for x in &a[1..]{if !is_var(x){out.insert(format!("value:{}",text(x)));}}if let Some(body)=v["body"].as_array(){for a in body{out.insert(format!("in:{}",text(&a[0])));}}out}
fn prefix_keys(n:Slot)->Vec<u32>{let a=b::address(n.into()).expect("validated slot");let mut p=1;let mut result=vec![p];p=(p<<6)|a[0] as u32;result.push(p);for &v in &a[1..]{p=(p<<2)|v as u32;result.push(p);}result}
fn path_to_key(p:&[u8])->u32{let mut k=1;for(i,&x)in p.iter().enumerate(){k=(k<<if i==0{6}else{2})|x as u32;}k}
/// Exact structural unfolding, port of frozen Python rule; cannot infer new facts.
pub fn unfold(outer:&str,bv:&Value,inner:&str,cv:&Value,i:usize)->R<Value>{
 if bv["kind"]=="fact"||cv["kind"]=="fact"{return Err("unfold shape".into())}
 let bb=arr(&bv["body"])?;let cb=arr(&cv["body"])?;let bg=arr(&bv["guards"])?;let cg=arr(&cv["guards"])?;
 let p=arr(bb.get(i).ok_or("unfold index")?)?;let h=arr(&cv["head"])?;if p.len()!=h.len()||p.first()!=h.first()||h.len()<2||!h[1..].iter().all(is_var){return Err("unfold pattern".into())}
 let mut map:BTreeMap<String,Value>=BTreeMap::new();for(x,y)in h[1..].iter().zip(&p[1..]){if map.insert(s(x)?.to_owned(),y.clone()).is_some(){return Err("unfold repeated variable".into())}}
 let mut used:BTreeSet<String>=BTreeSet::new();for a in std::iter::once(&bv["head"]).chain(bb).chain(bg){for x in arr(a)?{if is_var(x){used.insert(s(x)?.to_owned());}}}
 let mut n=0;for a in cb.iter().chain(cg){for x in arr(a)?{if is_var(x)&&!map.contains_key(s(x)?){while used.contains(&format!("?fresh{n}")){n+=1;}let k=format!("?fresh{n}");n+=1;used.insert(k.clone());map.insert(s(x)?.to_owned(),json!(k));}}}
 let sub=|a:&Value|->R<Value>{Ok(Value::Array(arr(a)?.iter().map(|x|x.as_str().and_then(|k|map.get(k)).cloned().unwrap_or_else(||x.clone())).collect()))};
 let mut body=bb[..i].to_vec();for a in cb{body.push(sub(a)?);}body.extend_from_slice(&bb[i+1..]);let mut guards=vec![];for a in cg{guards.push(sub(a)?);}guards.extend_from_slice(bg);
 Ok(json!({"kind":"macro","head":bv["head"],"body":body,"guards":guards,"deps":[outer,inner],"at":i}))
}
fn deps(v:&Value)->R<Vec<Id>>{if v["kind"]!="macro"{return Ok(vec![])}let d=arr(&v["deps"])?;if d.len()!=2||d[0]==d[1]||v.as_object().map_or(true,|m|m.len()!=6)||v["at"].as_u64().is_none(){return Err("macro shape".into())}d.iter().map(|x|parse_id(s(x)?)).collect()}
fn validate(sc:&Value,v:&Value)->R<String>{let raw=canon(v)?;if raw.len()>MAX_BODY{return Err("body cap".into())}if v["kind"]=="macro"{deps(v)?;let mut x=v.clone();let m=x.as_object_mut().ok_or("macro")?;m.remove("deps");m.remove("at");m.insert("kind".into(),json!("rule"));b::validate_cell(sc,&x).map_err(err)?;id(v)}else{b::validate_cell(sc,v).map_err(err)}}
#[derive(Clone,Debug)]
struct Cell{ id:Id, body:Value, active:bool, bytes:usize }
#[derive(Default,Clone)]
pub struct State{
 cells:BTreeMap<Slot,Cell>, ids:BTreeMap<Id,Slot>, post:BTreeMap<String,Posting>,
 // Prefix key carries a depth sentinel. Exact descendant counts, not semantic probability.
 tree:BTreeMap<u32,BTreeMap<String,u32>>, children:BTreeMap<Slot,Posting>, bytes:usize, seq:Slot,
}
impl State{
 fn cell(&self,r:&Id)->R<(Slot,&Cell)>{let n=*self.ids.get(r).ok_or("unknown id")?;Ok((n,&self.cells[&n]))}
 fn active(&self,r:&Id)->R<(Slot,&Cell)>{let(n,c)=self.cell(r)?;if !c.active{return Err("inactive cell".into())}Ok((n,c))}
 fn check_cell(&self,sc:&Value,n:Slot,c:&Cell)->R<()>{b::address(n.into()).map_err(err)?;if self.cells.contains_key(&n)||self.ids.contains_key(&c.id){return Err("duplicate slot/id".into())}if validate(sc,&c.body)?!=b::hex(&c.id){return Err("cell digest".into())}if self.bytes.checked_add(c.bytes).filter(|x|*x<=MAX_BYTES).is_none(){return Err("store body cap".into())}
  let ds=deps(&c.body)?;if !ds.is_empty(){let(a,outer)=self.cell(&ds[0])?;let(z,inner)=self.cell(&ds[1])?;if a>=n||z>=n||(c.active&&(!outer.active||!inner.active)){return Err("dependency order/activity".into())}let k=usize::try_from(c.body["at"].as_u64().ok_or("at")?).map_err(err)?;if unfold(&b::hex(&ds[0]),&outer.body,&b::hex(&ds[1]),&inner.body,k)?!=c.body{return Err("macro proof".into())}}
  Ok(())
 }
 fn index(&mut self,n:Slot,v:&Value,on:bool){for t in tags(v){if on{self.post.entry(t.clone()).or_default().insert(n);}else if let Some(p)=self.post.get_mut(&t){p.remove(&n);if p.is_empty(){self.post.remove(&t);}}for k in prefix_keys(n){if on{*self.tree.entry(k).or_default().entry(t.clone()).or_default()+=1;}else{let m=self.tree.get_mut(&k).expect("index invariant");let count=m.get_mut(&t).expect("tag invariant");*count-=1;if *count==0{m.remove(&t);}if m.is_empty(){self.tree.remove(&k);}}}}}
 fn insert(&mut self,n:Slot,c:Cell)->R<()>{for p in deps(&c.body)?{let parent=*self.ids.get(&p).ok_or("parent")?;self.children.entry(parent).or_default().insert(n);}if c.active{self.index(n,&c.body,true);}self.bytes+=c.bytes;self.ids.insert(c.id,n);self.cells.insert(n,c);Ok(())}
 fn disable(&mut self,n:Slot){let body=self.cells[&n].body.clone();self.index(n,&body,false);self.cells.get_mut(&n).unwrap().active=false;}
 fn sorted_ids(&self,p:&Posting)->Vec<String>{let mut a:Vec<_>=p.iter().map(|n|self.cells[n].id).collect();a.sort_unstable();a.iter().map(hex_id).collect()}
 fn descend(&self,p:&mut Vec<u8>,ts:&BTreeSet<String>,found:&mut Posting,events:&mut Vec<Value>,trace:bool){let k=path_to_key(p);let Some(m)=self.tree.get(&k) else{return};let ok=ts.iter().all(|t|m.contains_key(t));if trace{events.push(json!({"event":"clue","path":p,"passed":ok}));}if !ok{return}if p.len()==5{let n=b::slot(p.as_slice().try_into().unwrap()).unwrap() as Slot;if let Some(c)=self.cells.get(&n){if c.active&&ts.is_subset(&tags(&c.body)){found.insert(n);}}}else{for i in 0..if p.is_empty(){64}else{4}{p.push(i);self.descend(p,ts,found,events,trace);p.pop();}}}
 pub fn find(&self,ts:&BTreeSet<String>,route:&str,trace:bool)->R<(Vec<String>,Vec<Value>)>{let mut events=vec![];let found:Posting=match route{"tree"=>{let mut f=Posting::new();self.descend(&mut vec![],ts,&mut f,&mut events,trace);f},"flat"=>self.cells.iter().filter(|(_,c)|c.active&&ts.is_subset(&tags(&c.body))).map(|(n,_)|*n).collect(),"inverted"=>{if ts.is_empty(){self.cells.iter().filter(|(_,c)|c.active).map(|(n,_)|*n).collect()}else{let lists:Option<Vec<_>>=ts.iter().map(|t|self.post.get(t)).collect();match lists{None=>Posting::new(),Some(l)=>l.iter().min_by_key(|p|p.len()).unwrap().iter().filter(|n|l.iter().all(|p|p.contains(*n))).copied().collect()}}},_=>return Err("route".into())};Ok((self.sorted_ids(&found),events))}
 fn lookup(&self,tag:&str)->Vec<String>{self.post.get(tag).map(|p|self.sorted_ids(p)).unwrap_or_default()}
 fn inspect(&self,r:&Id)->R<Value>{let(n,c)=self.active(r)?;let p=b::address(n.into()).map_err(err)?;let a=head(&c.body);let mut producers=BTreeSet::new();if let Some(body)=c.body["body"].as_array(){for a in body{producers.extend(self.lookup(&format!("out:{}",text(&a[0]))));}}let mut links:Vec<_>=deps(&c.body)?.iter().map(|d|b::hex(d)).collect();links.sort();Ok(json!({"id":b::hex(r),"address":p,"hex":format!("0x{:x}",n-1),"clues":tags(&c.body),"body":c.body,"links":links,"consumers":self.lookup(&format!("in:{}",text(&a[0]))),"producers":producers}))}
 fn snapshot(&self,sc:&Value)->Value{let rows:Vec<_>=self.cells.iter().map(|(n,c)|json!({"slot":n,"id":b::hex(&c.id),"body":c.body,"active":c.active})).collect();json!({"schema":sc,"sequence":self.seq,"cells":rows})}
 fn closure(&self,r:&Id)->R<Posting>{let(n,_)=self.active(r)?;let mut q=VecDeque::from([n]);let mut seen=Posting::new();while let Some(n)=q.pop_front(){if self.cells[&n].active&&seen.insert(n){if let Some(ch)=self.children.get(&n){q.extend(ch);}}}Ok(seen)}
}
const DDL:&str="CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL); CREATE TABLE IF NOT EXISTS cell(slot INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,body TEXT NOT NULL,active INTEGER NOT NULL CHECK(active IN(0,1))); CREATE TABLE IF NOT EXISTS dep(child TEXT REFERENCES cell(id),parent TEXT REFERENCES cell(id),PRIMARY KEY(child,parent)); CREATE INDEX IF NOT EXISTS dep_parent ON dep(parent);";
fn version(c:&Connection)->R<i64>{c.query_row("PRAGMA data_version",[],|r|r.get(0)).map_err(err)}
fn sequence(c:&Connection)->R<Slot>{let n:i64=c.query_row("SELECT seq FROM sqlite_sequence WHERE name='cell'",[],|r|r.get(0)).optional().map_err(err)?.unwrap_or(0);if n<0||n>i64::from(b::MAX_SLOT){return Err("sequence capacity".into())}Ok(n as Slot)}
fn load(c:&Connection,sc:&Value)->R<State>{let mut st=State::default();let mut q=c.prepare("SELECT slot,id,body,active FROM cell ORDER BY slot").map_err(err)?;let mut rows=q.query([]).map_err(err)?;while let Some(row)=rows.next().map_err(err)?{let n:i64=row.get(0).map_err(err)?;let n=Slot::try_from(n).map_err(err)?;let raw:String=row.get(2).map_err(err)?;if raw.len()>MAX_BODY{return Err("body cap".into())}let v:Value=serde_json::from_str(&raw).map_err(err)?;if canon(&v)?!=raw{return Err("noncanonical stored body".into())}let rid:String=row.get(1).map_err(err)?;let on:i64=row.get(3).map_err(err)?;if on!=0&&on!=1{return Err("activity flag".into())}let item=Cell{id:parse_id(&rid)?,body:v,active:on==1,bytes:raw.len()};st.check_cell(sc,n,&item)?;st.insert(n,item)?;}drop(rows);drop(q);
 let mut expected=BTreeSet::new();for(n,cell)in &st.cells{for p in deps(&cell.body)?{expected.insert((b::hex(&st.cells[n].id),b::hex(&p)));}}
 let mut stmt=c.prepare("SELECT child,parent FROM dep").map_err(err)?;let mut rows=stmt.query([]).map_err(err)?;while let Some(r)=rows.next().map_err(err)?{let a:String=r.get(0).map_err(err)?;let z:String=r.get(1).map_err(err)?;if !expected.remove(&(a,z)){return Err("dependency integrity".into())}}if !expected.is_empty(){return Err("missing dependency".into())}st.seq=sequence(c)?;if st.cells.keys().next_back().is_some_and(|n|*n>st.seq){return Err("sequence integrity".into())}Ok(st)}
pub struct Store{conn:Connection,sc:Value,st:State,version:i64,poisoned:bool}
impl Store{
 pub fn open(path:&Path,sc:Value)->R<Self>{b::schema(&sc).map_err(err)?;let existed=path.exists();let mut c=Connection::open(path).map_err(err)?;c.busy_timeout(Duration::from_secs(2)).map_err(err)?;c.execute_batch("PRAGMA foreign_keys=ON; PRAGMA trusted_schema=OFF; PRAGMA synchronous=FULL;").map_err(err)?;
 // A preexisting file must already have the BCE schema. No automatic repair of unknown DBs.
 let v=version(&c)?;let tx=c.transaction_with_behavior(TransactionBehavior::Immediate).map_err(err)?;if !existed{tx.execute_batch(DDL).map_err(err)?;tx.execute("INSERT INTO meta VALUES('schema',?1)",[canon(&sc)?]).map_err(err)?;}let stored:String=tx.query_row("SELECT v FROM meta WHERE k='schema'",[],|r|r.get(0)).map_err(err)?;if stored!=canon(&sc)?{return Err("schema mismatch".into())}let st=load(&tx,&sc)?;tx.commit().map_err(err)?;if version(&c)?!=v{return Err("external update: reopen".into())}Ok(Self{conn:c,sc,st,version:v,poisoned:false})}
 fn fresh(&self)->R<()>{if self.poisoned{return Err("uncertain commit: reopen and reconcile".into())}if version(&self.conn)?!=self.version{return Err("external update: reopen".into())}Ok(())}
 pub fn add(&mut self,v:Value,allow_macro:bool,crash:&str)->R<Value>{self.fresh()?;if v["kind"]=="macro"&&!allow_macro{return Err("macro authority".into())}let rid=validate(&self.sc,&v)?;let r=parse_id(&rid)?;if let Ok((_,c))=self.st.cell(&r){if !c.active{return Err("revoked identity".into())}return Ok(json!({"id":rid,"events":[]}))}let n=self.st.seq.checked_add(1).ok_or("capacity")?;let raw=canon(&v)?;let c=Cell{id:r,body:v,active:true,bytes:raw.len()};self.st.check_cell(&self.sc,n,&c)?;diag("single_begin_wait");let tx=self.conn.transaction_with_behavior(TransactionBehavior::Immediate).map_err(err)?;diag("single_begin_done");if version(&tx)?!=self.version{return Err("external update: reopen".into())}tx.execute("INSERT INTO cell(slot,id,body,active) VALUES(?1,?2,?3,1)",params![n,rid,raw]).map_err(err)?;for d in deps(&c.body)?{tx.execute("INSERT INTO dep VALUES(?1,?2)",params![rid,b::hex(&d)]).map_err(err)?;}if crash=="precommit"{std::process::exit(17)}self.poisoned=true;diag("single_commit_begin");tx.commit().map_err(err)?;diag("single_commit_end");if crash=="postcommit"{std::process::exit(23)}self.st.insert(n,c)?;self.st.seq=n;self.poisoned=false;Ok(json!({"id":rid,"events":[{"event":"spark_memory_add","cell":rid,"slot":n}]}))}
 // Atomic append of explicit facts/rules only. Macros still require compose.
 pub fn add_batch(&mut self,values:&[Value],crash:&str)->R<Value>{
  self.fresh()?;
  if values.is_empty()||values.len()>32{return Err("batch count".into())}
  if !matches!(crash,""|"precommit"|"postcommit"){return Err("crash phase".into())}
  diag("bulk_validate_begin");
  let mut next=self.st.clone();let mut pending=Vec::new();let mut ids=Vec::new();let mut bytes=0usize;
  for v in values{
   if !matches!(v["kind"].as_str(),Some("fact"|"rule")){return Err("bulk explicit facts/rules only".into())}
   let rid=validate(&self.sc,v)?;let r=parse_id(&rid)?;let raw=canon(v)?;
   bytes=bytes.checked_add(raw.len()).ok_or("batch bytes")?;if bytes>65536{return Err("batch bytes".into())}
   if let Ok((_,c))=next.cell(&r){if !c.active||&c.body!=v{return Err("revoked or conflicting identity".into())}ids.push(rid);continue}
   let n=next.seq.checked_add(1).ok_or("capacity")?;let c=Cell{id:r,body:v.clone(),active:true,bytes:raw.len()};
   next.check_cell(&self.sc,n,&c)?;next.insert(n,c)?;next.seq=n;pending.push((n,rid.clone(),raw));ids.push(rid);
  }
  diag("bulk_validate_end");
  if pending.is_empty(){return Ok(json!({"ids":ids,"inserted":0}))}
  diag("bulk_begin_wait");let tx=self.conn.transaction_with_behavior(TransactionBehavior::Immediate).map_err(err)?;diag("bulk_begin_done");
  if version(&tx)?!=self.version{return Err("external update: reopen".into())}
  for(n,rid,raw)in &pending{tx.execute("INSERT INTO cell(slot,id,body,active) VALUES(?1,?2,?3,1)",params![n,rid,raw]).map_err(err)?;}
  diag("bulk_rows_written");if crash=="precommit"{std::process::exit(17)}
  self.poisoned=true;diag("bulk_commit_begin");tx.commit().map_err(err)?;diag("bulk_commit_end");if crash=="postcommit"{std::process::exit(23)}
  self.st=next;self.poisoned=false;Ok(json!({"ids":ids,"inserted":pending.len()}))
 }
 pub fn compose(&mut self,outer:&str,inner:&str,i:usize)->R<Value>{if outer==inner{return Err("same dependency".into())}let(_,a)=self.st.active(&parse_id(outer)?)?;let(_,z)=self.st.active(&parse_id(inner)?)?;let body=unfold(outer,&a.body,inner,&z.body,i)?;self.add(body,true,"")}
 pub fn revoke(&mut self,r:&str,crash:&str)->R<Value>{self.fresh()?;let affected=self.st.closure(&parse_id(r)?)?;let ids=self.st.sorted_ids(&affected);let tx=self.conn.transaction_with_behavior(TransactionBehavior::Immediate).map_err(err)?;if version(&tx)?!=self.version{return Err("external update: reopen".into())}for n in &affected{if tx.execute("UPDATE cell SET active=0 WHERE slot=?1 AND active=1",[n]).map_err(err)?!=1{return Err("mutation conflict".into())}}if crash=="precommit"{std::process::exit(17)}self.poisoned=true;tx.commit().map_err(err)?;if crash=="postcommit"{std::process::exit(23)}for n in affected{self.st.disable(n);}self.poisoned=false;let events:Vec<_>=ids.iter().map(|id|json!({"event":"spark_memory_revoke","cell":id})).collect();Ok(json!({"revoked":ids,"events":events}))}
 pub fn import(&mut self,v:&Value)->R<Value>{self.fresh()?;if self.st.seq!=0||!self.st.cells.is_empty(){return Err("import requires pristine DB".into())}if v["schema"]!=self.sc{return Err("schema mismatch".into())}let seq=v["sequence"].as_u64().filter(|n|*n<=u64::from(b::MAX_SLOT)).ok_or("sequence")? as Slot;let rows=arr(&v["cells"])?;if rows.len()>b::MAX_SLOT as usize{return Err("capacity".into())}let mut st=State::default();let mut prev=0;for x in rows{if x.as_object().map_or(true,|m|m.len()!=4){return Err("snapshot row shape".into())}let n=x["slot"].as_u64().filter(|n|*n<=u64::from(seq)).ok_or("slot")? as Slot;if n<=prev{return Err("slot order".into())}prev=n;let body=x["body"].clone();let c=Cell{id:parse_id(s(&x["id"])?)?,bytes:canon(&body)?.len(),body,active:x["active"].as_bool().ok_or("active")?};st.check_cell(&self.sc,n,&c)?;st.insert(n,c)?;}st.seq=seq;let tx=self.conn.transaction_with_behavior(TransactionBehavior::Immediate).map_err(err)?;if version(&tx)?!=self.version{return Err("external update: reopen".into())}for(n,c)in &st.cells{let rid=b::hex(&c.id);tx.execute("INSERT INTO cell(slot,id,body,active) VALUES(?1,?2,?3,?4)",params![n,rid,canon(&c.body)?,if c.active{1i64}else{0i64}]).map_err(err)?;for p in deps(&c.body)?{tx.execute("INSERT INTO dep VALUES(?1,?2)",params![rid,b::hex(&p)]).map_err(err)?;}}tx.execute("DELETE FROM sqlite_sequence WHERE name='cell'",[]).map_err(err)?;if seq>0{tx.execute("INSERT INTO sqlite_sequence(name,seq) VALUES('cell',?1)",[seq]).map_err(err)?;}self.poisoned=true;tx.commit().map_err(err)?;self.st=st;self.poisoned=false;Ok(json!({"cells":self.st.cells.len(),"sequence":seq,"events":[{"event":"spark_memory_import","cells":self.st.cells.len()}]}))}
 pub fn inspect(&self,r:&str)->R<Value>{self.fresh()?;let x=self.st.inspect(&parse_id(r)?)?;self.fresh()?;Ok(x)}
 pub fn snapshot(&self)->R<Value>{self.fresh()?;let x=self.st.snapshot(&self.sc);self.fresh()?;Ok(x)}
 pub fn find(&self,ts:&BTreeSet<String>,route:&str,trace:bool)->R<Value>{self.fresh()?;let(ids,events)=self.st.find(ts,route,trace)?;self.fresh()?;Ok(json!({"ids":ids,"events":events}))}
 pub fn benchmark(&self,queries:&[BTreeSet<String>],route:&str)->R<Value>{self.fresh()?;let mut ms=vec![];let mut checks=vec![];for _ in 0..5{let now=std::time::Instant::now();let mut matches=Vec::new();for ts in queries{matches.push(self.st.find(ts,route,false)?.0);}ms.push(now.elapsed().as_secs_f64()*1000.);checks.push(id(&json!(matches))?);}self.fresh()?;Ok(json!({"ms":ms,"checksums":checks,"header_bytes":std::mem::size_of::<Id>()+std::mem::size_of::<Slot>(),"body_bytes":self.st.bytes,"cells":self.st.cells.len()}))}
}

#[cfg(test)]
mod tests {
 use super::*;
 #[test] fn exact_id_encoding(){for i in 0..=255u8{let a=std::array::from_fn(|j|i.wrapping_add(j as u8));assert_eq!(hex_id(&a),b::hex(&a));assert_eq!(parse_id(&hex_id(&a)).unwrap(),a);}}
 #[test] fn prefix_address_unique(){let mut all=BTreeSet::new();for n in 1..=b::MAX_SLOT{let a=b::address(n).unwrap();let keys=prefix_keys(n as Slot);for i in 0..=5{assert_eq!(keys[i],path_to_key(&a[..i]));}assert!(all.insert(keys[5]));}assert_eq!(all.len(),16384);}
 #[test] fn macro_hygiene(){let a=json!({"kind":"rule","head":["link","?x","?y"],"body":[["reach","?x","?y"],["edge","?x","?fresh0"]],"guards":[]});let z=json!({"kind":"rule","head":["reach","?a","?b"],"body":[["edge","?a","?m"],["edge","?m","?b"]],"guards":[]});let m=unfold("outer",&a,"inner",&z,0).unwrap();assert_eq!(m["body"],json!([["edge","?x","?fresh1"],["edge","?fresh1","?y"],["edge","?x","?fresh0"]]));}
}

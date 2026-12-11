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

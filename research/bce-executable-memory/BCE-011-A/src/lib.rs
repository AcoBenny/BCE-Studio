//! BCE-011-A: exact portable foundation. No store, solver, learning or authority.
#![forbid(unsafe_code)]
use num_bigint::BigInt;
use num_rational::BigRational;
use num_traits::Zero;
use serde_json::Value;
use sha2::{Digest, Sha256};
use sha3::{digest::{ExtendableOutput, Update, XofReader}, Shake256};
use std::{collections::{BTreeMap, BTreeSet}, fmt::Write};

pub type Res<T> = Result<T, &'static str>;
pub type Hdc = [u64;16];
pub const MAX_SLOT:u32 = 16384;
pub const MAX_FEATURES:usize = 1024;

pub fn address(slot:u32)->Res<[u8;5]> {
    if !(1..=MAX_SLOT).contains(&slot) { return Err("cell capacity"); }
    let n=slot-1;
    Ok([(n>>8) as u8,((n>>6)&3) as u8,((n>>4)&3) as u8,((n>>2)&3) as u8,(n&3) as u8])
}
pub fn slot(a:[u8;5])->Res<u32> {
    if a[0]>=64 || a[1..].iter().any(|&v|v>=4) {return Err("address");}
    Ok(1+((a[0] as u32)<<8)+((a[1] as u32)<<6)+((a[2] as u32)<<4)+((a[3] as u32)<<2)+a[4] as u32)
}
fn quote(s:&str,o:&mut String) {
    o.push('"');
    for c in s.chars(){ match c {
        '"'=>o.push_str("\\\""), '\\'=>o.push_str("\\\\"), '\x08'=>o.push_str("\\b"), '\x0c'=>o.push_str("\\f"), '\n'=>o.push_str("\\n"), '\r'=>o.push_str("\\r"), '\t'=>o.push_str("\\t"),
        '\x20'..='\x7e'=>o.push(c),
        _=>{let mut b=[0u16;2];for u in c.encode_utf16(&mut b).iter(){write!(o,"\\u{:04x}",u).unwrap();}}
    }}
    o.push('"');
}
fn emit(v:&Value,o:&mut String,depth:usize)->Res<()> {
    if depth>64{return Err("JSON depth");}
    match v {
        Value::Null=>o.push_str("null"),Value::Bool(b)=>o.push_str(if *b{"true"}else{"false"}),
        Value::Number(n)=>{if !n.is_i64() && !n.is_u64(){return Err("non-integer JSON number");}write!(o,"{}",n).unwrap();},
        Value::String(s)=>quote(s,o),
        Value::Array(a)=>{o.push('[');for(i,x)in a.iter().enumerate(){if i>0{o.push(',');}emit(x,o,depth+1)?;}o.push(']');},
        Value::Object(m)=>{o.push('{');let mut keys:Vec<_>=m.keys().collect();keys.sort();for(i,k)in keys.iter().enumerate(){if i>0{o.push(',');}quote(k,o);o.push(':');emit(&m[*k],o,depth+1)?;}o.push('}');}
    }
    if o.len()>1_048_576{return Err("JSON size");}Ok(())
}
/// Python json.dumps(sort_keys=True,separators=(',',':'),ensure_ascii=True)
/// on supported integer/string/bool/null/array/object input. No floats or lone surrogates.
pub fn canonical(v:&Value)->Res<String>{let mut o=String::new();emit(v,&mut o,0)?;Ok(o)}
pub fn hex(b:&[u8])->String{let mut s=String::with_capacity(2*b.len());for x in b{write!(&mut s,"{:02x}",x).unwrap();}s}
pub fn identity(v:&Value)->Res<String>{Ok(hex(&Sha256::digest(canonical(v)?.as_bytes())))}

fn dim(t:&str)->Res<[i8;3]>{match t {"U"=>Ok([1,0,0]),"R"=>Ok([1,-1,0]),"I"=>Ok([0,1,0]),"P"=>Ok([1,1,0]),"L"|"W"|"H"|"X"|"Y"|"Z"=>Ok([0,0,1]),"AREA"=>Ok([0,0,2]),"VOL"=>Ok([0,0,3]),_=>Err("type")}}
fn positive(t:&str)->bool{matches!(t,"R"|"L"|"W"|"H")}
fn rat_string(v:&BigRational)->String{if v.denom()==&BigInt::from(1){v.numer().to_string()}else{format!("{}/{}",v.numer(),v.denom())}}
fn validate_rat(t:&str,v:&BigRational)->Res<()> {dim(t)?;if positive(t)&&v<=&BigRational::zero(){return Err("domain guard");}if v.numer().bits()>4096||v.denom().bits()>4096{return Err("numeric limit");}Ok(())}
fn digits(s:&str)->bool{!s.is_empty()&&s.bytes().all(|b|b.is_ascii_digit())}
pub fn quantity(t:&str,s:&str)->Res<BigRational>{
    if s.len()>128{return Err("quantity format");}
    let (a,b)=s.split_once('/').unwrap_or((s,"1"));
    let unsigned=a.strip_prefix('-').or_else(||a.strip_prefix('+')).unwrap_or(a);
    if !digits(unsigned)||!digits(b)||b.starts_with('0'){return Err("quantity format");}
    let n=a.parse::<BigInt>().map_err(|_|"quantity format")?;
    let d=b.parse::<BigInt>().map_err(|_|"quantity format")?;
    let v=BigRational::new(n,d);validate_rat(t,&v)?;
    if rat_string(&v)!=s{return Err("quantity not canonical");}Ok(v)
}
pub fn rule_dimensions(out:&str,a:&str,b:&str,op:&str)->Res<()> {
    let x=dim(a)?;let y=dim(b)?;let d=match op{"mul"=>std::array::from_fn(|i|x[i]+y[i]),"div"=>std::array::from_fn(|i|x[i]-y[i]),"add" if x==y=>x,_=>return Err("opcode/type")};if d!=dim(out)?{return Err("dimension mismatch");}Ok(())
}
pub fn calculate(out:&str,a:&str,x:&str,b:&str,y:&str,op:&str)->Res<String>{
    rule_dimensions(out,a,b,op)?;let x=quantity(a,x)?;let y=quantity(b,y)?;
    let z=match op{"mul"=>x*y,"div"=>{if y.is_zero(){return Err("division by zero");}x/y},"add"=>x+y,_=>return Err("opcode")};validate_rat(out,&z)?;let s=rat_string(&z);quantity(out,&s)?;Ok(s)
}
fn is_obj(s:&str)->bool{(1..=96).contains(&s.len())&&s.bytes().all(|b|b.is_ascii_alphanumeric()||b"_:.-".contains(&b))}
fn is_var(s:&str)->bool{s.strip_prefix('?').is_some_and(|x|(1..=63).contains(&x.len())&&x.bytes().all(|b|b.is_ascii_alphanumeric()||b==b'_'))}
fn is_pred(s:&str)->bool{(1..=48).contains(&s.len())&&s.as_bytes()[0].is_ascii_lowercase()&&s.bytes().all(|b|b.is_ascii_lowercase()||b.is_ascii_digit()||b==b'_')}
fn is_type(s:&str)->bool{s=="obj"||s=="int"||dim(s).is_ok()}
pub fn schema(v:&Value)->Res<BTreeMap<String,Vec<String>>>{
    let m=v.as_object().ok_or("schema")?;if m.is_empty()||m.len()>256{return Err("schema");}
    let mut r=BTreeMap::new();for(k,v)in m{if !is_pred(k){return Err("schema predicate");}let a=v.as_array().ok_or("schema arity")?;if !(1..=4).contains(&a.len()){return Err("schema arity");}let mut ts=vec![];for t in a{let t=t.as_str().ok_or("schema type")?;if !is_type(t){return Err("schema type");}ts.push(t.to_owned());}r.insert(k.clone(),ts);}Ok(r)
}
fn int_value(v:&Value)->bool{v.as_i64().is_some_and(|n|(-1_000_000_000_000..=1_000_000_000_000).contains(&n))}
fn atom(v:&Value,sc:&BTreeMap<String,Vec<String>>,types:&mut BTreeMap<String,String>,ground:bool)->Res<()> {
    let a=v.as_array().ok_or("atom")?;let p=a.first().and_then(Value::as_str).ok_or("atom")?;let ts=sc.get(p.strip_prefix('!').unwrap_or(p)).ok_or("atom predicate")?;if a.len()!=ts.len()+1{return Err("atom arity");}
    for(x,t)in a[1..].iter().zip(ts){if !ground && x.as_str().is_some_and(|s|s.starts_with('?')){let s=x.as_str().unwrap();if !is_var(s){return Err("variable type");}if let Some(old)=types.get(s){if old!=t{return Err("variable type");}}else{types.insert(s.to_owned(),t.clone());}continue;}
        match t.as_str(){"obj"=>{if !x.as_str().is_some_and(is_obj){return Err("object");}},"int"=>{if !int_value(x){return Err("integer");}},_=>{quantity(t,x.as_str().ok_or("quantity format")?)?;}}
    }Ok(())
}
fn typeof_value(v:&Value,types:&BTreeMap<String,String>)->Option<String>{if let Some(s)=v.as_str(){if s.starts_with('?'){return types.get(s).cloned();}if is_obj(s){return Some("obj".to_owned());}}if int_value(v){return Some("int".to_owned());}None}
/// Structural fact/rule validation only. Macro authority needs later store/proof port.
pub fn validate_cell(sc:&Value,b:&Value)->Res<String>{
    let sc=schema(sc)?;let m=b.as_object().ok_or("cell shape")?;let k=b["kind"].as_str().ok_or("kind")?;let mut types=BTreeMap::new();
    if k=="fact" {if m.len()!=2||!m.contains_key("atom"){return Err("fact fields");}atom(&b["atom"],&sc,&mut types,true)?;return identity(b);}
    if k!="rule"{return Err("macro authority not implemented");}
    if m.len()!=4||!["head","body","guards"].iter().all(|k|m.contains_key(*k)){return Err("rule fields");}
    let body=b["body"].as_array().ok_or("body")?;let guards=b["guards"].as_array().ok_or("guards")?;if !(1..=8).contains(&body.len())||guards.len()>8{return Err("rule shape");}
    for a in body{atom(a,&sc,&mut types,false)?;}
    for g in guards{let g=g.as_array().ok_or("guard")?;let op=g.first().and_then(Value::as_str).ok_or("guard")?;
        if op=="calc"&&g.len()==6{let op=g[1].as_str().ok_or("calc opcode")?;let out=g[2].as_str().ok_or("calc types")?;let x=g[3].as_str().filter(|x|x.starts_with('?')).ok_or("calc types")?;let y=g[4].as_str().filter(|x|x.starts_with('?')).ok_or("calc types")?;let z=g[5].as_str().filter(|x|x.starts_with('?')).ok_or("calc types")?;let tx=types.get(x).ok_or("calc types")?;let ty=types.get(y).ok_or("calc types")?;if types.get(z).is_some_and(|s|s!=out){return Err("calc types");}rule_dimensions(out,tx,ty,op)?;types.insert(z.to_owned(),out.to_owned());continue;}
        if g.len()!=3||!matches!(op,"eq"|"neq"|"gt"|"ge"){return Err("guard");}let x=typeof_value(&g[1],&types).ok_or("guard types")?;let y=typeof_value(&g[2],&types).ok_or("guard types")?;if x!=y||(matches!(op,"gt"|"ge")&&x!="int"){return Err("guard types");}
    }
    let before=types.len();atom(&b["head"],&sc,&mut types,false)?;if types.len()!=before{return Err("unbound head");}identity(b)
}

pub fn hv(feature:&str)->Hdc{
    let mut h=Shake256::default();Update::update(&mut h,b"BCE-C-v1:");Update::update(&mut h,feature.as_bytes());let mut raw=[0u8;128];h.finalize_xof().read(&mut raw);
    std::array::from_fn(|i|u64::from_le_bytes(raw[i*8..i*8+8].try_into().unwrap()))
}
pub fn vector_hex(v:&Hdc)->String {let mut raw=[0u8;128];for (i,w)in v.iter().enumerate(){raw[i*8..i*8+8].copy_from_slice(&w.to_le_bytes());}hex(&raw)}
pub fn parse_vector(s:&str)->Res<Hdc>{if s.len()!=256||!s.bytes().all(|b|b.is_ascii_hexdigit()){return Err("vector format");}let mut raw=[0u8;128];for i in 0..128{raw[i]=u8::from_str_radix(&s[i*2..i*2+2],16).map_err(|_|"vector format")?;}Ok(std::array::from_fn(|i|u64::from_le_bytes(raw[i*8..i*8+8].try_into().unwrap())))}
pub fn distance(a:&Hdc,b:&Hdc)->u32 {a.iter().zip(b).map(|(x,y)|(x^y).count_ones()).sum()}
pub fn bundle(features:&[String])->Res<Hdc>{
    if features.len()>MAX_FEATURES||features.iter().any(|s|s.len()>4096){return Err("feature capacity");}
    let fs:BTreeSet<_>=features.iter().collect();let n=fs.len();if n==0{return Ok([0;16]);}
    let bits=(usize::BITS-n.leading_zeros())as usize;let mut planes=vec![[0u64;16];bits];
    for f in fs{let mut c=hv(f);for p in &mut planes{for j in 0..16{let next=p[j]&c[j];p[j]^=c[j];c[j]=next;}}}
    let tie=hv("tie");let threshold=n/2+1;let mut out=[0u64;16];
    for j in 0..16{let mut equal=u64::MAX;let mut above=0;for i in (0..bits).rev(){let p=planes[i][j];if (threshold>>i)&1==1{equal&=p;}else{above|=equal&p;equal&=!p;}}
        out[j]=above|equal;if n%2==0{let mut eq=u64::MAX;for i in 0..bits{let p=planes[i][j];eq&=if ((n/2)>>i)&1==1{p}else{!p};}out[j]|=eq&tie[j];}}
    Ok(out)
}
#[cfg(test)]mod tests{
use super::*;
#[test]fn all_addresses(){for i in 1..=MAX_SLOT{assert_eq!(slot(address(i).unwrap()),Ok(i));}assert!(address(0).is_err());assert!(address(MAX_SLOT+1).is_err());assert!(slot([0,4,0,0,0]).is_err());}
#[test]fn exact_numbers(){assert_eq!(calculate("I","U","24","R","6","div"),Ok("4".into()));assert_eq!(calculate("P","U","24","I","4","mul"),Ok("96".into()));assert!(quantity("R","0").is_err());assert!(quantity("U","2/4").is_err());assert!(calculate("I","U","24","U","6","div").is_err());}
#[test]fn exact_hdc(){assert_eq!(std::mem::size_of::<Hdc>(),128);assert_eq!(distance(&[0;16],&[u64::MAX;16]),1024);assert_eq!(bundle(&[]),Ok([0;16]));let f="a".to_owned();assert_eq!(bundle(&[f.clone(),f]),Ok(hv("a")));}
#[test]fn exact_canon(){let v=serde_json::json!({"z":"é😃\u{7f}","a":1});assert_eq!(canonical(&v).unwrap(),r#"{"a":1,"z":"\u00e9\ud83d\ude03\u007f"}"#);assert!(canonical(&serde_json::json!(1.5)).is_err());}
}

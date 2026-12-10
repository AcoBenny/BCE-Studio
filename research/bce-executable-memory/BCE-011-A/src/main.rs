#![forbid(unsafe_code)]
use bce_native_foundation as b;
use serde_json::{json,Value};
use std::{io::{self,BufRead,Read,Write},time::Instant,hint::black_box};
fn s(v:&Value)->b::Res<&str>{v.as_str().ok_or("string")}
fn handle(v:&Value)->b::Res<Value>{
    match s(&v["op"])?{
        "address"=>{let n=v["slot"].as_u64().and_then(|n|u32::try_from(n).ok()).ok_or("slot")?;Ok(json!(b::address(n)?))},
        "slot"=>{let a=v["address"].as_array().ok_or("address")?;if a.len()!=5{return Err("address");}let mut r=[0u8;5];for(i,x)in a.iter().enumerate(){r[i]=x.as_u64().and_then(|n|u8::try_from(n).ok()).ok_or("address")?;}Ok(json!(b::slot(r)?))},
        "identity"=>Ok(json!({"canonical":b::canonical(&v["value"])?,"sha256":b::identity(&v["value"])?})),
        "quantity"=>{b::quantity(s(&v["type"])?,s(&v["value"])?)?;Ok(v["value"].clone())},
        "calc"=>Ok(json!(b::calculate(s(&v["out"])?,s(&v["a"])?,s(&v["x"])?,s(&v["b"])?,s(&v["y"])?,s(&v["kind"])?)?)),
        "cell"=>Ok(json!(b::validate_cell(&v["schema"],&v["body"])?)),
        "hv"=>{let f=s(&v["feature"])?;if f.len()>4096{return Err("feature size");}Ok(json!(b::vector_hex(&b::hv(f))))},
        "bundle"=>{let f=v["features"].as_array().ok_or("features")?;if f.len()>b::MAX_FEATURES{return Err("feature capacity");}let fs=f.iter().map(|x|s(x).map(str::to_owned)).collect::<b::Res<Vec<_>>>()?;Ok(json!(b::vector_hex(&b::bundle(&fs)?)))},
        "distance"=>Ok(json!(b::distance(&b::parse_vector(s(&v["a"])?)?,&b::parse_vector(s(&v["b"])?)?))),
        "benchmark"=>{
            let start=Instant::now();let a:Vec<_>=(0..4096).map(|i|b::hv(&format!("bench:cell:{i}"))).collect();let q:Vec<_>=(0..64).map(|i|b::hv(&format!("bench:query:{i}"))).collect();let setup_ms=start.elapsed().as_secs_f64()*1000.;let mut runs=vec![];let mut sums=vec![];
            for _ in 0..5{let t=Instant::now();let mut sum=0u64;for x in black_box(&q){for y in black_box(&a){sum+=b::distance(x,y)as u64;}}sums.push(black_box(sum));runs.push(t.elapsed().as_secs_f64()*1000.);}
            Ok(json!({"pairs":4096*64,"rounds":5,"setup_ms":setup_ms,"ms":runs,"sums":sums,"vector_payload_bytes":(4096+64)*std::mem::size_of::<b::Hdc>()}))
        },_=>Err("operation")
    }
}
fn main()->io::Result<()> {
    let stdin=io::stdin();let mut input=stdin.lock();let mut out=io::BufWriter::new(io::stdout().lock());
    loop{let mut raw=Vec::new();let n=(&mut input).take(1_048_577).read_until(b'\n',&mut raw)?;if n==0{break;}if n>1_048_576 {writeln!(out,"{{\"status\":\"HOLD\",\"reason\":\"request size\"}}")?;break;}
        let answer=match serde_json::from_slice::<Value>(&raw){Ok(v)=>match handle(&v){Ok(x)=>json!({"status":"OK","value":x}),Err(e)=>json!({"status":"HOLD","reason":e})},Err(_)=>json!({"status":"HOLD","reason":"JSON"})};writeln!(out,"{}",answer)?;
    }out.flush()
}

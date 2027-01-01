//! Independent Rust reference and bounded multi-process stream sharding.
//! No external dependencies or network. Identical disjoint PRNG ranges.
use std::env;
use std::process::{Command, Stdio};
use std::time::Instant;
const SEED: u64 = 42;
const MULT: u64 = 2_685_821_657_736_338_717;
const LIMIT: u64 = 25_000_000;

fn transition(mut x: u64) -> u64 { x ^= x >> 12; x ^= x << 25; x ^= x >> 27; x }
fn apply(m: &[u64;64], mut x: u64) -> u64 {
    let mut y=0; while x!=0 { let bit=x.trailing_zeros() as usize; y^=m[bit]; x&=x-1; } y
}
fn jump(mut state: u64, mut steps: u64) -> u64 {
    let mut m=std::array::from_fn(|i|transition(1u64<<i));
    while steps>0 { if steps&1!=0 {state=apply(&m,state);} steps>>=1; if steps!=0 {let old=m;m=std::array::from_fn(|i|apply(&old,old[i]));} } state
}
fn sign(a:i128,b:i128)->i8 {
    if a==0{return b.signum() as i8;}if b==0{return a.signum() as i8;}
    if a.signum()==b.signum(){return a.signum() as i8;}
    let aa=a*a;let bb=2*b*b;if aa==bb{0}else if aa>bb{a.signum() as i8}else{b.signum() as i8}
}
fn cutoff()->u64 {
    // floor(2^32 (2 + sqrt(2)) / 4): exactly the native finite-grid rule.
    let scale=1i128<<32;let(mut lo,mut hi)=(0u64,1u64<<32);
    while lo<hi{let mid=lo+(hi-lo+1)/2;if sign(2*scale-4*mid as i128,scale)>=0{lo=mid}else{hi=mid-1;}}lo
}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
struct Shard {start:u64,len:u64,zero:u64,one:u64,end:u64,hash:u64}
fn worker(start:u64,len:u64)->Result<Shard,String>{
    if len==0 || start>LIMIT || len>LIMIT-start{return Err("invalid shard range".into());}
    let mut state=jump(SEED,start);let threshold=cutoff();let mut one=0;let mut hash=14_695_981_039_346_656_037u64;
    for _ in 0..len {state=transition(state);let bit=(state.wrapping_mul(MULT)>>32)>=threshold;one+=u64::from(bit);let word=if bit{(1u64<<40)-1}else{0};hash=(hash^word).wrapping_mul(1_099_511_628_211);}
    Ok(Shard{start,len,zero:len-one,one,end:state,hash})
}
fn parse(s:&str)->Result<Shard,String>{
    let v:Vec<u64>=s.split_whitespace().map(|x|x.parse::<u64>().map_err(|_|"invalid worker integer".to_string())).collect::<Result<_,_>>()?;
    if v.len()!=6{return Err("invalid worker frame".into());}Ok(Shard{start:v[0],len:v[1],zero:v[2],one:v[3],end:v[4],hash:v[5]})
}
fn aggregate(mut shards:Vec<Shard>,total:u64)->Result<(u64,u64),String>{
    shards.sort_unstable_by_key(|s|s.start);let(mut offset,mut zero,mut one)=(0u64,0u64,0u64);
    for s in shards{if s.start!=offset||s.len==0||s.len>total-offset||s.zero>s.len||s.one!=s.len-s.zero||s.end!=jump(SEED,s.start+s.len){return Err("invalid/overlapping shard".into());}offset+=s.len;zero+=s.zero;one+=s.one;}
    if offset!=total{return Err("shard gap".into());}Ok((zero,one))
}
fn coordinate(total:u64,n:u64)->Result<(),String>{
    if total==0||total>LIMIT||n==0||n>16||n>total{return Err("resource budget".into());}
    let start=Instant::now();let exe=env::current_exe().map_err(|e|e.to_string())?;let mut children=Vec::new();
    for i in 0..n{let lo=i*total/n;let hi=(i+1)*total/n;let child=Command::new(&exe).args(["worker",&lo.to_string(),&(hi-lo).to_string()]).stdout(Stdio::piped()).spawn().map_err(|e|e.to_string())?;children.push(child);}
    let mut results=Vec::new();for c in children{let output=c.wait_with_output().map_err(|e|e.to_string())?;if !output.status.success(){return Err("worker failed".into());}results.push(parse(std::str::from_utf8(&output.stdout).map_err(|e|e.to_string())?)?);}
    let (zero,one)=aggregate(results.clone(),total)?;let elapsed=start.elapsed().as_secs_f64();let begin=Instant::now();let serial=worker(0,total)?;let serial_secs=begin.elapsed().as_secs_f64();
    if (zero,one)!=(serial.zero,serial.one){return Err("serial parity failure".into());}
    // Independently recompute every result to validate shard continuity and hash.
    for s in &results{if *s!=worker(s.start,s.len)?{return Err("shard replay mismatch".into());}}
    println!("{{\"backend\":\"Rust native CPU\",\"scope\":\"local multi-process disjoint ranges, not network cluster\",\"preparations\":{},\"logical_slots\":{},\"workers\":{},\"zero\":{},\"one\":{},\"serial_fnv64\":\"{}\",\"parallel_seconds\":{},\"serial_seconds\":{},\"independent_replay\":true}}",total,total*40,n,zero,one,serial.hash,elapsed,serial_secs);Ok(())
}
fn run()->Result<(),String>{let args:Vec<String>=env::args().collect();if args.len()!=4{return Err("usage: nexus-stream worker START LENGTH | coordinate TOTAL WORKERS".into());}let a=args[2].parse::<u64>().map_err(|_|"invalid argument")?;let b=args[3].parse::<u64>().map_err(|_|"invalid argument")?;match args[1].as_str(){"worker"=>{let s=worker(a,b)?;println!("{} {} {} {} {} {}",s.start,s.len,s.zero,s.one,s.end,s.hash);Ok(())},"coordinate"=>coordinate(a,b),_=>Err("unknown command".into())}}
fn main(){if let Err(e)=run(){eprintln!("nexus-stream: {e}");std::process::exit(2);}}
#[cfg(test)]
mod tests{use super::*;
#[test]fn jump_exact(){let mut x=SEED;for i in 0..4096{assert_eq!(jump(SEED,i),x);x=transition(x);}}
#[test]fn partition_exact(){let serial=worker(0,250000).unwrap();let parts=(0..4).map(|i|worker(i*62500,62500).unwrap()).collect();assert_eq!(aggregate(parts,250000).unwrap(),(serial.zero,serial.one));}
#[test]fn reject_overlap(){let a=worker(0,10).unwrap();assert!(aggregate(vec![a,a],20).is_err());assert!(aggregate(vec![worker(1,9).unwrap()],10).is_err());assert!(worker(LIMIT,1).is_err());}
}

mod algorithm;
mod baseline;
use std::hint::black_box;
use std::time::Instant;
fn gcd(mut a:u32,mut b:u32)->u32{while b!=0{let r=a%b;a=b;b=r;}a}
fn main(){
 let k:usize=std::env::args().nth(1).unwrap().parse().unwrap();
 let which:u32=std::env::args().nth(2).unwrap().parse().unwrap();
 let mut result=0i64;let start=Instant::now();
 for _ in 0..k{
 for n in [15u32,21u32]{
 for a in 2..n{if gcd(n,a)!=1{continue}
 for t in 4..=6{
 let x=black_box([n,a,t]);
 let(v,_)=black_box(if which==0{baseline::shor(&x)}else{algorithm::shor_opt(&x)}).unwrap();
 result=result.wrapping_add(v.iter().sum::<i64>());
 }}}}
 println!("{} {}",start.elapsed().as_nanos(),black_box(result));
}

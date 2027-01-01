//! Host-only bounded exact synthesis for GF(2^12), polynomial 0x1053.
//! Input/output gate rows use native KMB CX=33, CCX=49. No arbitrary circuits.
use std::io::{self, Read};
const MAX_GATES:usize=4096;
const MAX_TRIALS:u64=100_000;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
struct Gate {op:u8,a:u8,b:u8,c:u8}
impl Gate {
    fn target(self)->u8 {if self.op==33 {self.b}else{self.c}}
    fn controls(self)->u64 { (1u64<<self.a)|if self.op==49 {1u64<<self.b}else{0} }
    fn valid(self)->bool {
        if self.op==33 {self.a<36 && self.b<36 && self.a!=self.b && self.a/12==self.b/12&&self.c==0}
        else {self.op==49&&self.a<12&&(12..24).contains(&self.b)&&(24..36).contains(&self.c)}
    }
}
fn commute(a:Gate,b:Gate)->bool {
    a.controls()&(1<<b.target())==0 && b.controls()&(1<<a.target())==0
}
fn simulate(g:&[Gate],mut bits:u64)->u64{
    for p in g {
        let c=p.controls(); if bits&c==c {bits^=1u64<<p.target();}
    } bits
}
// independent long division, unlike tensor parity evaluation
fn mul(a:u64,b:u64)->u64{
    let mut p=0;for i in 0..12{if b>>i&1!=0 {p^=a<<i;}}
    for j in (12..=22).rev(){if p>>j&1!=0{p^=0x1053<<(j-12);}}p
}
// Structure check guarantees no degree>2, neither input can depend on the
// output, no affine constants, output linear in dirty z plus bilinear a*b.
fn verify(g:&[Gate])->bool{
    if g.len()>MAX_GATES||g.iter().any(|p|!p.valid()){return false}
    if simulate(g,0)!=0{return false;}
    for i in 0..36 {
        if simulate(g,1u64<<i)!=1u64<<i{return false;}
    }
    for i in 0..12 {for j in 0..12 {
        let a=1u64<<i;let b=1u64<<j;
        if simulate(g,a|(b<<12))!=a|(b<<12)|(mul(a,b)<<24){return false}
    }} true
}
fn cost(g:&[Gate])->(usize,usize,usize){
    let ccx=g.iter().filter(|p|p.op==49).count();(ccx,0,g.len())
}
fn prune(g:&mut Vec<Gate>)->usize{
    let old=g.len(); let mut i=0;
    while i<g.len(){
        let mut found=None;
        for j in i+1..g.len(){
            if !commute(g[i],g[j]){break;}
            if g[i]==g[j]{found=Some(j);break;}
        }
        if let Some(j)=found{g.remove(j);g.remove(i);i=0;}else{i+=1;}
    }
    old-g.len()

}
fn scramble(g:&mut Vec<Gate>,r:&mut Rng){
    if g.len()<2{return}
    let i=r.idx(g.len()-1);let a=g[i];let b=g[i+1];
    if commute(a,b){g.swap(i,i+1);return}
    if a.op!=33||b.op!=33{return}
    // Matrix identity: adjacent non-reciprocal CNOT chain can transpose
    // order by adding the transitive CX. This adds one gate temporarily.
    let c=if a.b==b.a&&a.a!=b.b{Gate{op:33,a:a.a,b:b.b,c:0}}
        else if b.b==a.a&&b.a!=a.b{Gate{op:33,a:b.a,b:a.b,c:0}}
        else{return};
    if g.len()>=MAX_GATES{return}
    g[i]=b;g[i+1]=a;g.insert(i+2,c);
}
struct Rng(u64);
impl Rng{fn idx(&mut self,n:usize)->usize{self.0^=self.0<<13;self.0^=self.0>>7;self.0^=self.0<<17;(self.0%n as u64) as usize}}
fn main()->Result<(),String>{
    let mut args=std::env::args().skip(1);
    let trials:u64=args.next().ok_or("trials")?.parse().map_err(|_|"trials")?;
    let seed:u64=args.next().ok_or("seed")?.parse().map_err(|_|"seed")?;
    if trials>MAX_TRIALS||seed==0||args.next().is_some(){return Err("budget".into())}
    let mut s=String::new();io::stdin().read_to_string(&mut s).map_err(|_|"stdin")?;
    if s.len()>100_000{return Err("source too large".into())}
    let mut best=Vec::new();
    for row in s.lines() {let v:Vec<u8>=row.split_whitespace().map(str::parse).collect::<Result<_,_>>().map_err(|_|"gate")?;
        let p=match v.as_slice(){[33,a,b]=>Gate{op:33,a:*a,b:*b,c:0},[49,a,b,c]=>Gate{op:49,a:*a,b:*b,c:*c},_=>return Err("gate".into())};
        if !p.valid()||best.len()==MAX_GATES{return Err("unsupported gate".into())}best.push(p);
    }
    if !verify(&best){return Err("incumbent semantic proof failed".into())}
    let original=cost(&best);let mut admitted=0;let mut proof_rejected=0;let mut not_improved=0;
    let mut rng=Rng(seed);
    for t in 0..trials {
        let mut trial=best.clone();
        let k=if t==0{0}else{rng.idx(128)+1};
        for _ in 0..k {scramble(&mut trial,&mut rng);}
        prune(&mut trial);
        let c=cost(&trial);let b=cost(&best);
        if c.0<=b.0&&c.1<=b.1&&c.2<b.2 {
            if verify(&trial){best=trial;admitted+=1;}else{proof_rejected+=1;}
        }else{not_improved+=1;}
    }
    if !verify(&best){return Err("final proof failed".into())}
    eprintln!("original={} final={} ccx={} admitted={} proof_rejected={} not_improved={} trials={}",original.2,best.len(),cost(&best).0,admitted,proof_rejected,not_improved,trials);
    for p in best{if p.op==33{println!("33 {} {}",p.a,p.b)}else{println!("49 {} {} {}",p.a,p.b,p.c)}} Ok(())
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]fn chain_identity(){
        for a in 0..3{for b in 0..3{for c in 0..3{if a==b||b==c||a==c{continue}
            let x=Gate{op:33,a,b,c:0};let y=Gate{op:33,a:b,b:c,c:0};let z=Gate{op:33,a,b:c,c:0};
            for s in 0..8{assert_eq!(simulate(&[x,y],s),simulate(&[y,x,z],s));assert_eq!(simulate(&[y,x],s),simulate(&[x,y,z],s));}
        }}}
    }
    #[test]fn cancels_and_refuses(){let x=Gate{op:33,a:1,b:2,c:0};let y=Gate{op:33,a:3,b:4,c:0};let mut g=vec![x,y,x];assert_eq!(prune(&mut g),2);assert_eq!(g,vec![y]);assert!(!verify(&[]));}
}

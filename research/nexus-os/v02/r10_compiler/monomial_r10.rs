//! R10 persistent exact signed monomial synthesis; R9 fallback ordering preserved.
//! Basis permutation + phase exponent of exp(i*pi/4), serialized in u128.
use std::collections::HashMap;
use std::io::{self, BufRead, Write};

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug, PartialOrd, Ord)]
struct Gate { op:u8, a:u8, b:u8, c:u8 }
const OPS:[&str;13]=["H","X","Y","Z","S","SDG","T","TDG","CX","CZ","SWAP","CCX","CCZ"];
fn arity(op:u8)->usize{if op>=11{3}else if op>=8{2}else{1}}
fn identity(n:usize)->u128{(0..1<<n).fold(0,|v,i|v|((i as u128)<<(8*i)))}
fn apply(g:Gate,x:u8)->(u8,u8){
 let a=(x>>g.a)&1; let b=(x>>g.b)&1;let c=(x>>g.c)&1;
 match g.op{
  1=>(x^(1<<g.a),0),2=>(x^(1<<g.a),if a==0{2}else{6}),3=>(x,4*a),
  4=>(x,2*a),5=>(x,6*a),6=>(x,a),7=>(x,7*a),
  8=>(x^(a<<g.b),0),9=>(x,4*a*b),10=>(x^((a^b)<<g.a)^((a^b)<<g.b),0),
  11=>(x^((a*b)<<g.c),0),12=>(x,4*a*b*c),_=>unreachable!()
 }
}
fn compose_gate(n:usize,p:u128,g:Gate)->u128{
 let mut z=0;for i in 0..1<<n{
  let x=(p>>(8*i)&255)as u8;let (q,r)=apply(g,x&15);
  z|=((q|(((x>>4)+r)&7)<<4) as u128)<<(8*i);
 }z
}
fn encode(n:usize,g:&[Gate])->u128{g.iter().fold(identity(n),|v,&p|compose_gate(n,v,p))}
fn compose(n:usize,p:u128,q:u128)->u128{
 let mut z=0;for i in 0..1<<n{
  let x=(p>>(8*i)&255)as u8;let y=(q>>(8*(x&15))&255)as u8;
  z|=((y&15|(((x>>4)+(y>>4))&7)<<4)as u128)<<(8*i);
 }z
}
fn inverse(n:usize,p:u128)->u128{
 let mut z=0;for i in 0..1<<n{let x=(p>>(8*i)&255)as u8;z|=((i as u8|((8-(x>>4))&7)<<4)as u128)<<(8*(x&15));}z
}
fn alphabet(n:usize)->Vec<Gate>{
 let n=n as u8;let mut v=vec![];
 for op in 1..13u8{for a in 0..n{
  if arity(op)==1{v.push(Gate{op,a,b:0,c:0});continue}
  for b in 0..n{if a==b || ((op==9||op==10||op>=11)&&a>b){continue}
   if arity(op)==2{v.push(Gate{op,a,b,c:0});continue}
   for c in 0..n{if c==a||c==b||op==12&&b>c{continue}v.push(Gate{op,a,b,c})}
  }
 }}v
}
fn cost(g:&[Gate])->[usize;5]{
 let mut c=[0;5];for x in g{c[0]+=(x.op==11)as usize;c[1]+=(x.op==12)as usize;
  c[2]+=match x.op{6|7=>1,11|12=>7,_=>0};c[3]+=match x.op{8|9=>1,10=>3,11|12=>6,_=>0};c[4]+=1;
 }c
}
fn dominates(a:[usize;5],b:[usize;5])->bool{a!=b&&(0..5).all(|i|a[i]<=b[i])}
#[derive(Clone, Copy)]
struct Word{g:[Gate;3],len:u8}
const ZERO:Gate=Gate{op:1,a:0,b:0,c:0};
impl Word{fn gates(&self)->&[Gate]{&self.g[..self.len as usize]}}
fn insert(table:&mut HashMap<u128,Word>,key:u128,g:&[Gate]){
 let c=cost(g);if let Some(old)=table.get(&key){if cost(old.gates())<=c{return}}
 let mut w=Word{g:[ZERO;3],len:g.len()as u8};w.g[..g.len()].copy_from_slice(g);table.insert(key,w);
}
fn dictionary(n:usize,a:&[Gate])->HashMap<u128,Word>{
 let mut t=HashMap::new();let i=identity(n);insert(&mut t,i,&[]);
 for &g in a{let x=compose_gate(n,i,g);insert(&mut t,x,&[g]);
  for &h in a{let y=compose_gate(n,x,h);insert(&mut t,y,&[g,h]);
   for &j in a{let z=compose_gate(n,y,j);insert(&mut t,z,&[g,h,j]);}
  }
 }t
}
fn parse_gate(row:&str,n:usize)->Result<Gate,String>{
 let mut parts=row.split_whitespace();let s=parts.next().ok_or("missing op")?;let op=OPS.iter().position(|&x|x==s).ok_or("unsupported op")? as u8;
 let q=parts.map(str::parse::<u8>).collect::<Result<Vec<_>,_>>().map_err(|_|"wire")?;
 if q.len()!=arity(op)||q.iter().any(|&x|x as usize>=n)||(0..q.len()).any(|i|q[..i].contains(&q[i])){return Err("wire shape".into())}
 Ok(Gate{op,a:q[0],b:*q.get(1).unwrap_or(&0),c:*q.get(2).unwrap_or(&0)})
}
fn render(g:Gate)->String{let a=[g.a,g.b,g.c];format!("{} {}",OPS[g.op as usize],a[..arity(g.op)].iter().map(|q|q.to_string()).collect::<Vec<_>>().join(" "))}
fn propose_cached(n:usize,g:&[Gate],budget:usize,a:&[Gate],t:&HashMap<u128,Word>)->Vec<(usize,usize,Vec<Gate>)>{
 let mut out:Vec<(usize,usize,Vec<Gate>)>=vec![];
 for i in 0..g.len(){if g[i].op==0{continue}
  let mut key=identity(n);
  for j in i..g.len().min(i+6){if g[j].op==0{break}key=compose_gate(n,key,g[j]);if j==i{continue}
   let old=cost(&g[i..=j]);
   let mut candidates=vec![];
   if let Some(w)=t.get(&key){candidates.push(w.gates().to_vec())}
   // One initial gate plus a <=3-gate exact suffix, all known semantics.
   if j-i+1>=4 {for &p in a{
    let residual=compose(n,inverse(n,encode(n,&[p])),key);
    if let Some(w)=t.get(&residual){let mut v=vec![p];v.extend_from_slice(w.gates());candidates.push(v)}
   }}
   candidates.sort_unstable_by_key(|v|(cost(v),v.clone()));candidates.dedup();
   for v in candidates.into_iter().filter(|v|dominates(cost(v),old)).take(3){
    assert_eq!(encode(n,&v),key);out.push((i,j+1,v));
   }
  }
 }
 out.sort_unstable_by_key(|(i,j,v)|{let a=cost(&g[*i..*j]);let b=cost(v);([a[0]-b[0],a[1]-b[1],a[2]-b[2],a[3]-b[3],a[4]-b[4]].map(|x|usize::MAX-x),*i,*j,v.clone())});
 out.truncate(budget);out
}
fn support(g:Gate)->u8{[g.a,g.b,g.c][..arity(g.op)].iter().fold(0,|m,&q|m|(1<<q))}
fn extended(n:usize,g:&[Gate],budget:usize,a:&[Gate],t:&HashMap<u128,Word>)->Vec<(usize,usize,Vec<Gate>)>{
 let mut out=vec![];
 for i in 0..g.len(){
  let(mut key,mut hs,mut ms)=(identity(n),0u8,0u8);let mut h=vec![];let mut mono=vec![];
  for j in i..g.len().min(i+10){
   let p=g[j];if p.op==0{hs|=support(p);h.push(p)}else{ms|=support(p);mono.push(p);key=compose_gate(n,key,p)}
   if hs&ms!=0{break}
   if mono.len()<2{continue}
   // R9 already covers <=6 entirely monomial gates; R10 additional
   // alternatives include long windows, disjoint H gaps, and 5-gate words.
   let old=cost(&g[i..=j]);
   let mut candidates=vec![];
   if let Some(w)=t.get(&key){candidates.push(w.gates().to_vec())}
   if mono.len()>=4{for &p in a{
     let z=compose(n,inverse(n,encode(n,&[p])),key);
     if let Some(w)=t.get(&z){let mut v=vec![p];v.extend_from_slice(w.gates());candidates.push(v)}
   }}
   // Bounded 2-prefix + <=3 residual search. Prefixes are actual
   // window gate shapes, no full quadratic alphabet expansion.
   if mono.len()>=5 && (old[0]+old[1]>=2 || mono.len()>=7){
     let mut prefix=mono.clone();prefix.sort_unstable();prefix.dedup();
     for &p in &prefix{for &q in &prefix{
       let z=compose(n,inverse(n,encode(n,&[p,q])),key);
       if let Some(w)=t.get(&z){let mut v=vec![p,q];v.extend_from_slice(w.gates());candidates.push(v)}
     }}
   }
   candidates.sort_unstable_by_key(|v|(cost(v),v.clone()));candidates.dedup();
   for v in candidates.into_iter().filter(|v|{let mut full=h.clone();full.extend(v);dominates(cost(&full),old)}).take(4){
     assert_eq!(encode(n,&v),key);
     let mut first=h.clone();first.extend_from_slice(&v);out.push((i,j+1,first));
     if !h.is_empty(){let mut last=v;last.extend_from_slice(&h);out.push((i,j+1,last));}
   }
  }
 }
 out.sort_unstable_by_key(|(i,j,v)|{let a=cost(&g[*i..*j]);let b=cost(v);([a[0]-b[0],a[1]-b[1],a[2]-b[2],a[3]-b[3],a[4]-b[4]].map(|x|usize::MAX-x),*i,*j,v.clone())});
 out.dedup();out.truncate(budget);out
}
#[cfg(test)]
fn propose(n:usize,g:&[Gate],budget:usize)->Vec<(usize,usize,Vec<Gate>)>{
 let a=alphabet(n);let t=dictionary(n,&a);propose_cached(n,g,budget,&a,&t)
}
fn main()->Result<(),String>{
 let stdin=io::stdin();let mut lines=stdin.lock().lines();let mut out=io::BufWriter::new(io::stdout().lock());
 let mut cache:HashMap<usize,(Vec<Gate>,HashMap<u128,Word>)>=HashMap::new();
 while let Some(header)=lines.next(){
  let header=header.map_err(|_|"stdin")?;
  if header=="quit"{break}
  let a:Vec<usize>=header.split_whitespace().map(str::parse).collect::<Result<_,_>>().map_err(|_|"header")?;
  if a.len()!=4||a[0]>1||!(1..=4).contains(&a[1])||a[2]>64||!(1..=64).contains(&a[3]){return Err("budget".into())}
  let (mode,n,ng,budget)=(a[0],a[1],a[2],a[3]);let mut g=vec![];
  for _ in 0..ng{let row=lines.next().ok_or("short source")?.map_err(|_|"source")?;if row.len()>100{return Err("row budget".into())}g.push(parse_gate(&row,n)?)}
  let hit=cache.contains_key(&n);let (alphabet,table)=cache.entry(n).or_insert_with(||{let a=alphabet(n);let t=dictionary(n,&a);(a,t)});
  let result=if mode==0{propose_cached(n,&g,budget,alphabet,table)}else{extended(n,&g,budget,alphabet,table)};
  writeln!(out,"{} {} {}",result.len(),u8::from(hit),table.len()).map_err(|_|"stdout")?;
  for (i,j,v) in result{writeln!(out,"{i} {j} {}",v.len()).map_err(|_|"stdout")?;for x in v{writeln!(out,"{}",render(x)).map_err(|_|"stdout")?}}
  out.flush().map_err(|_|"stdout")?;
 }Ok(())
}
#[cfg(test)]mod tests{use super::*;
 #[test]fn phase_y_and_inverse(){let y=Gate{op:2,a:0,b:0,c:0};let x=encode(1,&[y]);assert_eq!(x&255,33);assert_eq!((x>>8)&255,96);assert_eq!(compose(1,x,inverse(1,x)),identity(1));}
 #[test]fn cancels_exact_triple(){let g=[Gate{op:11,a:0,b:1,c:2},Gate{op:1,a:0,b:0,c:0},Gate{op:11,a:0,b:1,c:2}];let p=propose(3,&g,8);assert!(!p.is_empty());assert_eq!(encode(3,&g),encode(3,&p[0].2));assert_eq!(p[0].2.len(),2);}
 #[test]fn h_gap_exact(){let g=[Gate{op:8,a:0,b:1,c:0},Gate{op:0,a:2,b:0,c:0},Gate{op:8,a:0,b:1,c:0}];let a=alphabet(3);let t=dictionary(3,&a);let p=extended(3,&g,8,&a,&t);assert!(p.iter().any(|(i,j,v)|*i==0&&*j==3&&v.len()==1&&v[0].op==0&&v[0].a==2));}
 #[test]fn phase_sensitive(){let z=Gate{op:3,a:0,b:0,c:0};let x=Gate{op:1,a:0,b:0,c:0};assert_ne!(encode(1,&[x,z]),encode(1,&[z,x]));}
}

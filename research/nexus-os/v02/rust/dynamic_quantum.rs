#![cfg_attr(all(target_os="none",not(feature="kernel_service")),no_std)]
//! Exact bounded measurement/feedback, not a physical execution or noisy model.
const DIM:usize=16;
const BRANCH:usize=16;
const MAX_H:u32=20;
const MAX_OP:u32=128;
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
struct G { r:i64, i:i64 }
const ZERO:G=G{r:0,i:0};
impl G{
 fn add(self,b:G)->G{G{r:self.r+b.r,i:self.i+b.i}}
 fn sub(self,b:G)->G{G{r:self.r-b.r,i:self.i-b.i}}
 fn neg(self)->G{G{r:-self.r,i:-self.i}}
 fn s(self)->G{G{r:-self.i,i:self.r}}
 fn norm(self)->u64{(self.r*self.r+self.i*self.i) as u64}
}
#[repr(C)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct DynamicResult{
 pub version:u32,pub qubits:u32,pub measurements:u32,pub operations:u32,
 pub denominator:u64,pub numerators:[u64;BRANCH],
}
// Grammar: dynamic N; then one operation per line, no semicolons.
// H/X/Z/S q; CX c t; M q; if <earlier record index> <0|1> X|Z q or CX c t.
// Record bit 0 is first measurement. An M records but does not reset.
fn get_uint(s:Option<&str>,max:usize)->Result<usize,u32>{
 let s=s.ok_or(2u32)?;
 if s.is_empty() || s.len()>3 || !s.bytes().all(|b|b.is_ascii_digit()) ||
 (s.len()>1 && s.as_bytes()[0]==b'0'){return Err(2)}
 let n=s.parse::<usize>().map_err(|_|2u32)?;
 if n>max{return Err(3)} Ok(n)
}
fn gate(state:&mut [G;DIM],n:usize,op:&str,q:usize,t:usize){
 let b=1usize<<q;
 for j in 0..n {
  let k=j^b;
  match op {
   "H" if j&b==0=>{let a=state[j];let c=state[k];state[j]=a.add(c);state[k]=a.sub(c);}
   "X" if j&b==0=>state.swap(j,k),
   "Z" if j&b!=0=>state[j]=state[j].neg(),
   "S" if j&b!=0=>state[j]=state[j].s(),
   "CX" if j&b!=0 && j&(1<<t)==0=>state.swap(j,j^(1<<t)),
   _=>{}
  }
 }
}
pub fn evaluate(src:&[u8])->Result<DynamicResult,u32>{
 if src.is_empty() || src.len()>4096 || !src.iter().all(|&b|b==b'\n'||b==b'\r'||b==b'\t'||(32..=126).contains(&b)){return Err(1)}
 let text=core::str::from_utf8(src).map_err(|_|1u32)?;
 let mut lines=text.lines();
 let mut head=lines.next().ok_or(2u32)?.split_ascii_whitespace();
 if head.next()!=Some("dynamic"){return Err(2)}
 let q=get_uint(head.next(),4)?;
 if q==0||head.next().is_some(){return Err(3)}
 let n=1<<q;
 let mut states=[[ZERO;DIM];BRANCH];
 states[0][0]=G{r:1,i:0};
 let(mut m,mut h,mut ops)=(0usize,0u32,0u32);
 for line in lines{
  let mut tok=line.split_ascii_whitespace();
  let first=match tok.next(){None=>continue,Some(x)=>x};
  ops+=1;if ops>MAX_OP{return Err(3)}
  let (cond,op)=if first=="if"{
   let idx=get_uint(tok.next(),3)?;
   let value=get_uint(tok.next(),1)?;
   if idx>=m{return Err(3)}
   let op=tok.next().ok_or(2u32)?;
   if !matches!(op,"X"|"Z"|"CX"){return Err(2)}
   (Some((idx,value)),op)
  }else{(None,first)};
  if !matches!(op,"H"|"X"|"Z"|"S"|"CX"|"M"){return Err(2)}
  let a=get_uint(tok.next(),q-1)?;
  let t=if op=="CX"{let b=get_uint(tok.next(),q-1)?;if a==b{return Err(3)} b}else{0};
  if tok.next().is_some(){return Err(2)}
  if op=="H"{h+=1;if h>MAX_H{return Err(3)}}
  if op=="M"{
   if m==4{return Err(3)}
   for s in 0..1<<m {
    let dst=s|(1<<m);
    states[dst]=states[s];
    for j in 0..n{
     if j&(1<<a)!=0{states[s][j]=ZERO}else{states[dst][j]=ZERO}
    }
   }
   m+=1;
  }else{
   for s in 0..1<<m{
    if cond.map_or(true,|(idx,val)|(s>>idx)&1==val){
     gate(&mut states[s],n,op,a,t);
    }
   }
  }
 }
 if m==0{return Err(3)}
 let mut result=DynamicResult{version:1,qubits:q as u32,measurements:m as u32,operations:ops,denominator:1<<h,numerators:[0;BRANCH]};
 for s in 0..1<<m{result.numerators[s]=states[s][..n].iter().map(|g|g.norm()).sum()}
 if result.numerators.iter().sum::<u64>()!=result.denominator{return Err(4)}
 Ok(result)
}
/// Caller provides readable src[len] and writable aligned disjoint result storage.
/// Return 1 invalid buffers/text, 2 syntax, 3 bounds/type, 4 normalization.
#[no_mangle]
pub unsafe extern "C" fn nx_eval_dynamic_quantum(src:*const u8,len:usize,out:*mut DynamicResult)->u32{
 if src.is_null() || out.is_null() || len==0 || len>4096 || (out as usize)%core::mem::align_of::<DynamicResult>()!=0{return 1}
 let a=src as usize;let b=out as usize;
 let ae=match a.checked_add(len){Some(v)=>v,None=>return 1};
 let be=match b.checked_add(core::mem::size_of::<DynamicResult>()){Some(v)=>v,None=>return 1};
 if a<be && b<ae{return 1}
 match evaluate(core::slice::from_raw_parts(src,len)){
  Ok(v)=>{out.write(v);0}
  Err(e)=>e
 }
}
#[cfg(all(target_os="none",not(feature="kernel_service")))]
#[panic_handler]
fn panic(_:&core::panic::PanicInfo)->!{loop{}}
#[cfg(test)]
mod tests{
 use super::*;
 #[test]fn feedback(){let v=evaluate(b"dynamic 1\nH 0\nM 0\nif 0 1 X 0\nM 0").unwrap();assert_eq!(v.denominator,2);assert_eq!(&v.numerators[..4],&[1,1,0,0]);}
 #[test]fn phase(){let v=evaluate(b"dynamic 1\nH 0\nS 0\nS 0\nH 0\nM 0").unwrap();assert_eq!(&v.numerators[..2],&[0,4]);}
 #[test]fn refuse(){for s in ["dynamic 1\nM 0\nif 1 1 X 0","dynamic 1\nM 0\nif 0 1 H 0","dynamic 2\nCX 0 0\nM 0","dynamic 1\nH 0","dynamic 1\nM 0 extra"]{assert!(evaluate(s.as_bytes()).is_err())}}
}

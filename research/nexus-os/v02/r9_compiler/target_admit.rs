//! Freestanding NEXUS-QOS target-capability gate admission.
//! This checks declared logical hardware capabilities, NOT device calibration,
//! a physical layout/route, or quantum execution. Host must prove signed unitary.
#[repr(C)]#[derive(Clone,Copy,PartialEq,Eq)]
pub struct Gate{pub op:u8,pub a:u8,pub b:u8,pub c:u8}
#[repr(C)]#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct TargetReport{pub width:u32,pub gates:u32,pub depth:u32,pub interactions:u32}
fn arity(op:u8)->usize{match op{1..=8=>1,9..=11=>2,12..=13=>3,_=>0}}
fn valid(g:Gate,n:u32)->bool{
 let q=[g.a,g.b,g.c];let ar=arity(g.op);if ar==0{return false}
 for i in 0..3{
    if i<ar{if u32::from(q[i])>=n||q[..i].contains(&q[i]){return false}}
    else if q[i]!=0{return false}
 }true
}
pub fn admit(n:u32,gates:&[Gate],allowed:&[Gate],max_gates:u32,max_depth:u32)->Result<TargetReport,i32>{
 if n==0||n>4||gates.len()>64||allowed.len()>256||max_gates>64||max_depth>64{return Err(-1)}
 for (i,&g) in allowed.iter().enumerate(){if !valid(g,n)||allowed[..i].contains(&g){return Err(-1)}}
 if gates.len()>max_gates as usize{return Err(-2)}
 let mut ready=[0u32;4];let mut interactions=0;
 for &g in gates{
    if !valid(g,n){return Err(-1)}
    if !allowed.contains(&g){return Err(-3)}
    let ar=arity(g.op);let q=[g.a,g.b,g.c];let mut d=0;
    for &w in &q[..ar]{d=d.max(ready[w as usize]);}
    d+=1;if d>max_depth{return Err(-2)}
    for &w in &q[..ar]{ready[w as usize]=d;}
    interactions+=u32::from(ar>1);
 }
 Ok(TargetReport{width:n,gates:gates.len() as u32,depth:*ready.iter().max().unwrap_or(&0),interactions})
}
fn region<T>(p:*const T,n:usize)->Option<(usize,usize)>{
 let a=p as usize;if a==0||a%core::mem::align_of::<T>()!=0{return None}
 let b=n.checked_mul(core::mem::size_of::<T>())?;if b>isize::MAX as usize{return None}
 Some((a,a.checked_add(b)?))
}
/// # Safety
/// Caller supplies allocated, valid and disjoint regions. Null, malformed,
/// misaligned, overlapping, and oversized descriptors are refused.
#[no_mangle]pub unsafe extern "C" fn nx_target_admit(n:u32,g:*const Gate,ng:u32,a:*const Gate,na:u32,max_gates:u32,max_depth:u32,out:*mut TargetReport)->i32{
 if ng>64||na>256{return -1}
 let r=[region(g,ng as usize),region(a,na as usize),region(out,1)];
 if r.iter().any(|x|x.is_none()){return -4}
 let x=r.map(|v|v.unwrap());
 for i in 0..3{for j in i+1..3{if x[i].0<x[j].1&&x[j].0<x[i].1{return -4}}}
 match admit(n,core::slice::from_raw_parts(g,ng as usize),core::slice::from_raw_parts(a,na as usize),max_gates,max_depth){
   Ok(v)=>{out.write(v);0},Err(e)=>e
 }
}
#[cfg(test)]mod tests{use super::*;
 #[test]fn exact_cap(){let a=[Gate{op:9,a:0,b:1,c:0},Gate{op:2,a:2,b:0,c:0}];assert_eq!(admit(3,&a,&a,2,1).unwrap().depth,1);assert_eq!(admit(3,&a,&a[..1],2,2),Err(-3));assert_eq!(admit(3,&a,&a,2,0),Err(-2));}
 #[test]fn bad(){let a=[Gate{op:12,a:0,b:1,c:1}];assert_eq!(admit(3,&a,&a,2,2),Err(-1));}
}

//! Kernel-side no_std policy service, separate from the preserved user image.
//! All pointer arguments are kernel-owned buffers; callers validate user copy windows.
#![cfg_attr(target_os="none", no_std)]
#[cfg(target_os="none")]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>)->! { unsafe{core::arch::asm!("ud2",options(noreturn,nostack))} }

#[repr(C)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct Gate {pub op:u8,pub a:u8,pub b:u8,pub c:u8}
#[repr(C)]
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
struct Prob {a:i64,b:i64}
#[repr(C)]
#[derive(Clone,Copy)]
pub struct Job {abi:u32,kind:u32,width:u32,ngates:u32,exp:u32,outcomes:u32,status:u32,pad:u32,
 target:u64,done:u64,seed:u64,rng:u64,hash:u64,cookie:u64,gates:[Gate;64],probs:[Prob;32],counts:[u64;32]}
const _:()=assert!(core::mem::size_of::<Job>()==1104);
const DATA:u64=0x0000004000010000; const PAGE:u64=4096;

/// Capability offset within the single bounded user data page. No kernel/code/stack mappings.
/// Return -1 on invalid range, including integer wrap and cross-page requests.
#[no_mangle]
pub extern "C" fn nx_user_offset(address:u64,len:u32)->i32{
 let Some(offset)=address.checked_sub(DATA)else{return -1};
 let Some(end)=offset.checked_add(u64::from(len))else{return -1};
 if len==0||offset>=PAGE||end>PAGE{return -1} offset as i32
}
fn shape(j:&Job)->bool{
 j.abi==2&&(j.kind<=2||j.kind==5)&&j.width>=1&&j.width<=64&&j.ngates<=64&&j.target>0&&j.target<=25_000_000&&j.seed!=0&&j.rng!=0&&j.done<=j.target&&j.outcomes<=32&&j.exp<=20
}
fn transition(a:&Job,b:&Job,ret:i32,cookie:u64)->bool{
 if ret!=1||!shape(a)||!shape(b)||a.cookie!=cookie||b.cookie!=cookie||a.abi!=b.abi||a.kind!=b.kind||a.width!=b.width||a.ngates!=b.ngates||a.target!=b.target||a.seed!=b.seed||a.gates!=b.gates||a.pad!=b.pad||b.outcomes==0||!matches!(a.status,0|1)||(a.status==1&&a.done==a.target)||b.done<a.done||b.done-a.done!=(a.target-a.done).min(4096)||b.done>b.target||!matches!(b.status,1|2)||(b.status==2)!=(b.done==b.target){return false}
 if a.outcomes!=0&&(a.outcomes!=b.outcomes||a.exp!=b.exp||a.probs!=b.probs){return false}
 let mut sum=0u64;for i in 0..32{if b.counts[i]<a.counts[i]||(i>=b.outcomes as usize&&b.counts[i]!=0){return false} let Some(next)=sum.checked_add(b.counts[i])else{return false};sum=next;}
 sum==b.done
}
#[no_mangle]
pub unsafe extern "C" fn nx_job_transition(before:*const Job,after:*const Job,ret:i32,cookie:u64)->i32{
 if before.is_null()||after.is_null(){return 0} i32::from(transition(unsafe{&*before},unsafe{&*after},ret,cookie))
}
/// Exact terminal distribution and sample-trace equivalence for dense jobs only.
/// The order of dense outcome labels is the computational-basis order, not a
/// marginal comparison; the sparse ABI does not expose labels and is refused.
fn equivalent(a:&Job,b:&Job)->bool{
 if !shape(a)||!shape(b)||a.kind!=0||b.kind!=0||a.width!=b.width||a.width>5||a.status!=2||b.status!=2||a.done!=a.target||b.done!=b.target||a.target!=b.target||a.seed!=b.seed||a.outcomes!=1<<a.width||b.outcomes!=a.outcomes||a.counts!=b.counts||a.hash!=b.hash||a.rng!=b.rng{return false}
 let x=1i64<<a.exp;let y=1i64<<b.exp;
 for i in 0..a.outcomes as usize{let p=a.probs[i];let q=b.probs[i];if p.a.checked_mul(y).zip(q.a.checked_mul(x)).map(|(l,r)|l==r)!=Some(true)||p.b.checked_mul(y).zip(q.b.checked_mul(x)).map(|(l,r)|l==r)!=Some(true){return false}}
 true
}
#[no_mangle]
pub unsafe extern "C" fn nx_job_equivalent(a:*const Job,b:*const Job)->i32{if a.is_null()||b.is_null(){return 0}i32::from(equivalent(unsafe{&*a},unsafe{&*b}))}
#[no_mangle]
pub unsafe extern "C" fn nx_source_hash(p:*const u8,len:u32)->u64{if p.is_null()||len>4096{return 0}let mut h=14695981039346656037u64;for b in unsafe{core::slice::from_raw_parts(p,len as usize)}{h=(h^u64::from(*b)).wrapping_mul(1099511628211)} h}

// Rust may lower fixed-array operations to these freestanding routines; volatile
// byte accesses prevent LLVM from recursively recognizing the implementation.
#[cfg(target_os="none")]
#[no_mangle]
unsafe extern "C" fn memcpy(d:*mut u8,s:*const u8,n:usize)->*mut u8{for i in 0..n{unsafe{d.add(i).write_volatile(s.add(i).read_volatile())}}d}
#[cfg(target_os="none")]
#[no_mangle]
unsafe extern "C" fn memset(d:*mut u8,c:i32,n:usize)->*mut u8{for i in 0..n{unsafe{d.add(i).write_volatile(c as u8)}}d}
#[cfg(target_os="none")]
#[no_mangle]
unsafe extern "C" fn memmove(d:*mut u8,s:*const u8,n:usize)->*mut u8{if (d as usize)<(s as usize){for i in 0..n{unsafe{d.add(i).write_volatile(s.add(i).read_volatile())}}}else{for i in (0..n).rev(){unsafe{d.add(i).write_volatile(s.add(i).read_volatile())}}}d}
#[cfg(target_os="none")]
#[no_mangle]
unsafe extern "C" fn memcmp(a:*const u8,b:*const u8,n:usize)->i32{for i in 0..n{let x=unsafe{a.add(i).read_volatile()};let y=unsafe{b.add(i).read_volatile()};if x!=y{return i32::from(x)-i32::from(y)}}0}

#[cfg(feature="compiler")]
#[path="compiler.rs"] mod compiler;
#[cfg(feature="compiler")]
#[path="../r9_compiler/target_admit.rs"] mod target_admit;
#[cfg(feature="discovery")]
#[path="discover.rs"] mod discover;
#[cfg(feature="classical")]
#[path="classical.rs"] mod classical;
#[cfg(feature="classical")]
#[path="parameterized.rs"] mod parameterized;
#[cfg(feature="geometry")]
#[path="geometry_guest.rs"] mod geometry_guest;
#[cfg(feature="classical")]
#[path="control.rs"] mod control;
#[cfg(feature="filesystem")]
#[path="filesystem2.rs"] mod filesystem2;
#[cfg(feature="filesystem")]
#[path="filesystem3.rs"] mod filesystem3;
#[cfg(feature="filesystem")]
#[path="filesystem.rs"] mod filesystem;
#[cfg(feature="qec")]
#[path="qec.rs"] mod qec;
#[cfg(feature="qec")]
#[path="qecmodel.rs"] mod qecmodel;
#[cfg(feature="qec")]
#[path="qeccircuit.rs"] mod qeccircuit;
#[cfg(feature="qec")]
#[path="dynamic_quantum.rs"] mod dynamic_quantum;

#[cfg(test)]
mod tests{use super::*;
 fn job()->Job{Job{abi:2,kind:0,width:1,ngates:1,exp:1,outcomes:2,status:1,pad:0,target:4096,done:0,seed:42,rng:42,hash:0,cookie:99,gates:[Gate{op:1,a:0,b:0,c:0};64],probs:[Prob{a:1,b:0};32],counts:[0;32]}}
 #[test]fn pointer_capability(){assert_eq!(nx_user_offset(DATA,1),0);assert_eq!(nx_user_offset(DATA+4095,1),4095);assert_eq!(nx_user_offset(DATA+4095,2),-1);assert_eq!(nx_user_offset(DATA-1,4),-1);assert_eq!(nx_user_offset(u64::MAX,4),-1);assert_eq!(nx_user_offset(DATA,0),-1);assert_eq!(nx_user_offset(DATA+PAGE,1),-1)}
 #[test]fn immutable_job_and_counters(){let a=job();let mut b=a;b.done=4096;b.counts[0]=2048;b.counts[1]=2048;b.status=2;assert!(transition(&a,&b,1,99));let mut x=b;x.width=2;assert!(!transition(&a,&x,1,99));x=b;x.gates[0].op=2;assert!(!transition(&a,&x,1,99));x=b;x.counts[2]=1;assert!(!transition(&a,&x,1,99));assert!(!transition(&a,&b,-14,99));assert!(!transition(&a,&a,1,99));x=b;x.cookie=0;assert!(!transition(&a,&x,1,99));x=b;x.probs[0].a=2;assert!(!transition(&a,&x,1,99));x=b;x.counts[0]-=1;assert!(!transition(&a,&x,1,99))}
 #[test]fn exact_dense_equivalence(){let mut a=job();a.done=4096;a.status=2;a.counts[0]=2048;a.counts[1]=2048;let mut b=a;b.exp=2;b.probs[0].a=2;b.probs[1].a=2;assert!(equivalent(&a,&b));b.probs[0].a=1;assert!(!equivalent(&a,&b));b=a;b.kind=5;assert!(!equivalent(&a,&b));b=a;b.hash=1;assert!(!equivalent(&a,&b))}
}

#[cfg(feature="algorithms")]
#[path="algorithms.rs"] mod algorithms;

#[cfg(feature="math_discovery")]
#[path="math_discovery.rs"] mod math_discovery;

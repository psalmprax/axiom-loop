//! Bounded exact categorical QEC text model admission and independent dense replay.
//! No allocator, hardware error guarantee or untrusted-pointer dereference beyond
//! the caller-owned valid mapped buffers established by the kernel capability.
use core::{mem::{align_of,size_of},ptr,slice};
use super::qec::{QecLocation,QecAlternative,QecWide,QecResult,nx_qec_exact,nx_qec_exact_dense};
const MAX_SRC:usize=4096;const MAX_LOCS:usize=64;const MAX_ALTS:usize=256;const MAX_STATES:usize=4096;const MAX_DECISIONS:usize=2048;
#[repr(C)]
pub struct QecModelWorkspace {
 locations:[QecLocation;MAX_LOCS],alts:[QecAlternative;MAX_ALTS],
 selected:[QecWide;2*MAX_STATES],dense:[QecWide;2*MAX_STATES],
 selected_decisions:[u8;MAX_DECISIONS],dense_decisions:[u8;MAX_DECISIONS],
}
const _:[();271360]=[();size_of::<QecModelWorkspace>()];
#[repr(C)]
#[derive(Clone,Copy,Debug)]
pub struct QecModelReceipt{
 pub version:u32,pub detector_bits:u32,pub logical_bits:u32,pub locations:u32,pub alts:u32,pub states:u32,pub syndromes:u32,pub support:u32,
 pub selected_visits:u32,pub dense_visits:u32,pub selected_transitions:u32,pub dense_transitions:u32,pub grouped_terms:u32,pub reserved:[u32;3],
 pub denominator:QecWide,pub failure:QecWide,pub mass_hash:u64,pub decision_hash:u64,pub source_hash:u64,
}
const _:[();120]=[();size_of::<QecModelReceipt>()];
struct Parser<'a>{s:&'a[u8],i:usize}
impl<'a> Parser<'a>{
 fn skip(&mut self){while self.i<self.s.len()&&matches!(self.s[self.i],b' '|b'\t'|b'\n'|b'\r'){self.i+=1}}
 fn token(&mut self)->Option<&'a[u8]>{self.skip();let a=self.i;while self.i<self.s.len()&&!matches!(self.s[self.i],b' '|b'\t'|b'\n'|b'\r'){self.i+=1}if a==self.i{None}else{Some(&self.s[a..self.i])}}
 fn number(&mut self)->Option<u64>{let t=self.token()?;if t.len()>20{return None}let mut x=0u64;for &b in t{if !b.is_ascii_digit(){return None}x=x.checked_mul(10)?.checked_add(u64::from(b-b'0'))?}Some(x)}
}
fn checked_parse(s:&[u8],w:&mut QecModelWorkspace)->Option<(u32,u32,usize,usize)> {
 let mut p=Parser{s,i:0};if p.token()?!=b"qecmodel"{return None}let d=u32::try_from(p.number()?).ok()?;let l=u32::try_from(p.number()?).ok()?;let n=usize::try_from(p.number()?).ok()?;
 if d>11||!(1..=4).contains(&l)||d+l>12||n==0||n>MAX_LOCS{return None}let states=1u64<<(d+l);let mut alts=0usize;
 for i in 0..n{let den=p.number()?;let count=usize::try_from(p.number()?).ok()?;if den==0||count>64||alts.checked_add(count)?>MAX_ALTS{return None}let off=alts;let mut total=0u64;for _ in 0..count{let mask=p.number()?;let weight=p.number()?;if mask>=states{return None}total=total.checked_add(weight)?;if total>den{return None}w.alts[alts]=QecAlternative{mask:mask as u32,reserved:0,weight};alts+=1}
 w.locations[i]=QecLocation{offset:off as u32,len:count as u32,denominator:den};}
 if p.token().is_some(){return None}Some((d,l,n,alts))
}
fn region<T>(p:*const T,n:usize)->Option<(usize,usize)>{let a=p as usize;if p.is_null()||a%align_of::<T>()!=0{return None}let z=n.checked_mul(size_of::<T>())?;if z>isize::MAX as usize{return None}Some((a,a.checked_add(z)?))}
fn disjoint(a:(usize,usize),b:(usize,usize))->bool{a.1<=b.0||b.1<=a.0}
fn hash(mut h:u64,s:&[u8])->u64{for &b in s{h=(h^u64::from(b)).wrapping_mul(1099511628211)}h}
const FNV:u64=14695981039346656037;
/// 0 success. -1 invalid syntax/domain/capacity, -2 arithmetic bound from
/// native kernel, -3 transition bound, -4 bad/aligned/overlapping caller buffers,
/// -5 independent dense replay disagrees. Receipt/decisions untouched on refusal;
/// explicitly scratch workspace contents not preserved. Decisions copied only
/// after equality of every joint mass and every MAP label, incl tie-zero labels.
#[no_mangle]pub unsafe extern "C" fn nx_qecmodel_eval(src:*const u8,len:u32,work:*mut QecModelWorkspace,workbytes:u32,out:*mut QecModelReceipt,decisions:*mut u8,dcap:u32)->i32{
 let len=len as usize;let dcap=dcap as usize;if len==0||len>MAX_SRC||dcap==0||dcap>MAX_DECISIONS||workbytes as usize!=size_of::<QecModelWorkspace>(){return -1}
 let (Some(a),Some(b),Some(c),Some(e))=(region(src,len),region(work,1),region(out,1),region(decisions,dcap))else{return -4};let ranges=[a,b,c,e];for i in 0..ranges.len(){for j in i+1..ranges.len(){if !disjoint(ranges[i],ranges[j]){return -4}}}
 let s=unsafe{slice::from_raw_parts(src,len)};
 // All component fields are plain integers, so zero bytes initialize valid values.
 unsafe{ptr::write_bytes(work,0,1)};let w=unsafe{&mut*work};let Some((d,l,n,k))=checked_parse(s,w)else{return -1};let states=1usize<<(d+l);let synd=1usize<<d;if synd>dcap{return -1}
 let mut selected=QecResult::default();let mut dense=QecResult::default();let a=unsafe{nx_qec_exact(d,l,w.locations.as_ptr(),n as u32,w.alts.as_ptr(),k as u32,w.selected.as_mut_ptr(),(2*states) as u32,w.selected_decisions.as_mut_ptr(),synd as u32,&mut selected)};if a!=0{return a}
 let b=unsafe{nx_qec_exact_dense(d,l,w.locations.as_ptr(),n as u32,w.alts.as_ptr(),k as u32,w.dense.as_mut_ptr(),(2*states) as u32,w.dense_decisions.as_mut_ptr(),synd as u32,&mut dense)};if b!=0{return b}
 if selected.denominator!=dense.denominator||selected.failure!=dense.failure||selected.support!=dense.support||selected.transitions!=dense.transitions||selected.grouped_terms!=dense.grouped_terms||w.selected[..states]!=w.dense[..states]||w.selected_decisions[..synd]!=w.dense_decisions[..synd]{return -5}
 let mut mh=FNV;for q in &w.selected[..states]{mh=hash(hash(mh,&q.lo.to_le_bytes()),&q.hi.to_le_bytes())}let dh=hash(FNV,&w.selected_decisions[..synd]);let sh=hash(FNV,s);
 let result=QecModelReceipt{version:1,detector_bits:d,logical_bits:l,locations:n as u32,alts:k as u32,states:states as u32,syndromes:synd as u32,support:selected.support,selected_visits:selected.state_visits,dense_visits:dense.state_visits,selected_transitions:selected.transitions,dense_transitions:dense.transitions,grouped_terms:selected.grouped_terms,reserved:[0;3],denominator:selected.denominator,failure:selected.failure,mass_hash:mh,decision_hash:dh,source_hash:sh};
 unsafe{out.write(result);ptr::copy_nonoverlapping(w.selected_decisions.as_ptr(),decisions,synd)};0
}

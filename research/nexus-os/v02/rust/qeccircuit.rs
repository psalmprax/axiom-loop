//! Bounded Clifford circuit-to-categorical Pauli fault compiler, exact native
//! evaluation with independent dense replay. A deterministic *model*, not a
//! claim of physical noise calibration, non-Pauli faults, or quantum hardware.
use core::{mem::{align_of,size_of},ptr,slice};
use super::qec::{QecLocation,QecAlternative,QecWide,QecResult,nx_qec_exact,nx_qec_exact_dense};
const G:usize=64;const A:usize=960;const STATES:usize=4096;const DEC:usize=2048;const SRC:usize=4096;
const H:u8=1;const S:u8=2;const CX:u8=3;const CZ:u8=4;const I:u8=5;const R:u8=6;const M:u8=7;
#[derive(Clone,Copy,Debug)]struct Gate{op:u8,a:u8,b:u8,rec:u8,den:u64,w:u64}
const EMPTY:Gate=Gate{op:0,a:0,b:0,rec:0,den:0,w:0};
#[repr(C)]pub struct CircuitWorkspace{locations:[QecLocation;G],alts:[QecAlternative;A],selected:[QecWide;2*STATES],dense:[QecWide;2*STATES],selected_decisions:[u8;DEC],dense_decisions:[u8;DEC]}
const _:[();282624]=[();size_of::<CircuitWorkspace>()];
#[repr(C)]#[derive(Clone,Copy,Debug)]pub struct CircuitReceipt{
 pub version:u32,pub qubits:u32,pub gates:u32,pub measurements:u32,pub detector_bits:u32,pub logical_bits:u32,pub locations:u32,pub alts:u32,pub states:u32,pub syndromes:u32,pub support:u32,pub ideal_check_mask:u32,pub selected_visits:u32,pub dense_visits:u32,pub selected_transitions:u32,pub dense_transitions:u32,pub grouped_terms:u32,pub noisy_locations:u32,pub reserved:[u32;2],
 pub denominator:QecWide,pub failure:QecWide,pub mass_hash:u64,pub decision_hash:u64,pub source_hash:u64,pub catalog_hash:u64,
}
const _:[();144]=[();size_of::<CircuitReceipt>()];
struct Parser<'a>{s:&'a[u8],i:usize}
impl<'a> Parser<'a>{fn tok(&mut self)->Option<&'a[u8]>{while self.i<self.s.len()&&matches!(self.s[self.i],b' '|b'\t'|b'\r'|b'\n'){self.i+=1}let a=self.i;while self.i<self.s.len()&&!matches!(self.s[self.i],b' '|b'\t'|b'\r'|b'\n'){self.i+=1}if a==self.i{None}else{Some(&self.s[a..self.i])}}fn num(&mut self)->Option<u64>{let t=self.tok()?;if t.len()>20{return None}let mut x=0u64;for &b in t{if !b.is_ascii_digit(){return None}x=x.checked_mul(10)?.checked_add(u64::from(b-b'0'))?}Some(x)}}
struct Circuit{q:u32,g:usize,d:u32,l:u32,m:u32,gates:[Gate;G],checks:[u64;12]}
fn parse(src:&[u8])->Option<Circuit>{let mut p=Parser{s:src,i:0};if p.tok()?!=b"qeccircuit"{return None}let q=u32::try_from(p.num()?).ok()?;let g=usize::try_from(p.num()?).ok()?;let d=u32::try_from(p.num()?).ok()?;let l=u32::try_from(p.num()?).ok()?;if !(1..=8).contains(&q)||g==0||g>G||d>11||!(1..=4).contains(&l)||d+l>12{return None}
 let mut gates=[EMPTY;G];let mut m=0u32;
 for gate in &mut gates[..g]{let op=match p.tok()?{b"H"=>H,b"S"=>S,b"CX"=>CX,b"CZ"=>CZ,b"I"=>I,b"R"=>R,b"M"=>M,_=>return None};let a=u8::try_from(p.num()?).ok()?;if u32::from(a)>=q{return None}let b=if op==CX||op==CZ{let b=u8::try_from(p.num()?).ok()?;if u32::from(b)>=q||a==b{return None}b}else{0};let den=p.num()?;let w=p.num()?;let count=match op{H|S|I=>3,CX|CZ=>15,R|M=>1,_=>return None};if den==0||w.checked_mul(count)?>den{return None}let rec=if op==M{let old=m;m+=1;old as u8}else{0};*gate=Gate{op,a,b,rec,den,w};}
 if m==0{return None}let allowed=if m==64{u64::MAX}else{(1u64<<m)-1};let mut checks=[0u64;12];for x in &mut checks[..(d+l) as usize]{*x=p.num()?;if *x==0||*x&!allowed!=0{return None}}if p.tok().is_some(){return None}Some(Circuit{q,g,d,l,m,gates,checks})}
#[derive(Clone,Copy,Debug,Default)]struct Pauli{x:u16,z:u16,p:u8}
fn bit(q:u8)->u16{1u16<<q}
/// Backward Heisenberg parity expectation on the *ideal* circuit. The map for
/// an included measurement is M0† O M0 - M1† O M1 = Z O when O commutes with Z,
/// zero otherwise. Excluded measurements dephase O. Reset maps I/Z to I and
/// X/Y to zero. A surviving Pauli with no X support fixes initial |0...0>.
fn ideal(c:&Circuit,mask:u64)->Option<u32>{let mut v=Pauli::default();for &g in c.gates[..c.g].iter().rev(){let a=bit(g.a);let b=bit(g.b);match g.op{
 H=>{let x=v.x&a!=0;let z=v.z&a!=0;if x&&z{v.p=(v.p+2)&3}if x!=z{v.x^=a;v.z^=a}},
 S=>{if v.x&a!=0{v.z^=a;v.p=(v.p+3)&3}}, // S† X S = -Y = i^3 XZ
 CX=>{if v.x&a!=0{v.x^=b}if v.z&b!=0{v.z^=a}},
 CZ=>{let x=v.x&a!=0;let y=v.x&b!=0;if x&&y{v.p=(v.p+2)&3}if x{v.z^=b}if y{v.z^=a}},
 I=>{},R=>{if v.x&a!=0{return None}v.z&=!a},M=>{if v.x&a!=0{return None}if mask&(1u64<<g.rec)!=0{v.z^=a}},_=>return None}}
 if v.x!=0||v.p&1!=0{return None}Some(u32::from(v.p==2))}
fn apply(g:Gate,v:&mut Pauli,records:&mut u64){let a=bit(g.a);let b=bit(g.b);match g.op{
 H=>{if (v.x&a!=0)!=(v.z&a!=0){v.x^=a;v.z^=a}},S=>{if v.x&a!=0{v.z^=a}},CX=>{if v.x&a!=0{v.x^=b}if v.z&b!=0{v.z^=a}},CZ=>{if v.x&a!=0{v.z^=b}if v.x&b!=0{v.z^=a}},I=>{},R=>{v.x&=!a;v.z&=!a},M=>{if v.x&a!=0{*records^=1u64<<g.rec}},_=>{}}}
fn signature(c:&Circuit,at:usize,mut v:Pauli,mut records:u64)->u32{for &g in &c.gates[at+1..c.g]{apply(g,&mut v,&mut records)}let mut sig=0u32;for (i,&m) in c.checks[..(c.d+c.l) as usize].iter().enumerate(){sig|=((records&m).count_ones()&1)<<i}sig}
fn set_pauli(v:&mut Pauli,q:u8,p:u8){let m=bit(q);if p&1!=0{v.x|=m}if p&2!=0{v.z|=m}}
const FNV:u64=14695981039346656037;fn hash(mut h:u64,s:&[u8])->u64{for &b in s{h=(h^u64::from(b)).wrapping_mul(1099511628211)}h}
fn catalog(c:&Circuit,w:&mut CircuitWorkspace)->Option<(usize,u32,u64)>{let mut k=0usize;let mut noisy=0u32;let mut h=FNV;for (i,&g) in c.gates[..c.g].iter().enumerate(){let off=k;if g.w!=0{noisy+=1;let count=match g.op{CX|CZ=>15,H|S|I=>3,R|M=>1,_=>return None};for j in 1..=count{if k>=A{return None}let mut v=Pauli::default();let mut rec=0u64;match g.op{CX|CZ=>{set_pauli(&mut v,g.a,j&3);set_pauli(&mut v,g.b,j>>2)},H|S|I=>set_pauli(&mut v,g.a,j),R=>set_pauli(&mut v,g.a,1),M=>rec=1u64<<g.rec,_=>return None}let mask=signature(c,i,v,rec);w.alts[k]=QecAlternative{mask,reserved:0,weight:g.w};k+=1;}}
 let den=if g.w==0{1}else{g.den};let len=(k-off) as u32;w.locations[i]=QecLocation{offset:off as u32,len,denominator:den};h=hash(h,&(i as u32).to_le_bytes());h=hash(h,&[g.op,g.a,g.b,g.rec]);h=hash(h,&g.den.to_le_bytes());h=hash(h,&g.w.to_le_bytes());h=hash(h,&den.to_le_bytes());h=hash(h,&len.to_le_bytes());for a in &w.alts[off..k]{h=hash(hash(h,&a.mask.to_le_bytes()),&a.weight.to_le_bytes());}}
 Some((k,noisy,h))}
fn region<T>(p:*const T,n:usize)->Option<(usize,usize)>{let a=p as usize;if p.is_null()||a%align_of::<T>()!=0{return None}let z=n.checked_mul(size_of::<T>())?;if z>isize::MAX as usize{return None}Some((a,a.checked_add(z)?))}fn disjoint(a:(usize,usize),b:(usize,usize))->bool{a.1<=b.0||b.1<=a.0}
/// 0 success. -1 malformed/domain/size, -2 arithmetic bound, -3 transition cap,
/// -4 pointer/alias, -5 replay disagreement, -6 nondeterministic ideal check.
/// Output receipt and labels unchanged on refusal; scratch can be overwritten.
#[no_mangle]pub unsafe extern "C" fn nx_qeccircuit_eval(src:*const u8,len:u32,work:*mut CircuitWorkspace,workbytes:u32,out:*mut CircuitReceipt,decisions:*mut u8,dcap:u32)->i32{
 let len=len as usize;let dcap=dcap as usize;if len==0||len>SRC||dcap==0||dcap>DEC||workbytes as usize!=size_of::<CircuitWorkspace>(){return -1}let(Some(a),Some(b),Some(c),Some(e))=(region(src,len),region(work,1),region(out,1),region(decisions,dcap))else{return -4};let ranges=[a,b,c,e];for i in 0..ranges.len(){for j in i+1..ranges.len(){if !disjoint(ranges[i],ranges[j]){return -4}}}let s=unsafe{slice::from_raw_parts(src,len)};
 let Some(c)=parse(s)else{return -1};let mut ideal_mask=0u32;for (j,&mask) in c.checks[..(c.d+c.l) as usize].iter().enumerate(){let Some(v)=ideal(&c,mask)else{return -6};ideal_mask|=v<<j}let states=1usize<<(c.d+c.l);let synd=1usize<<c.d;if synd>dcap{return -1}
 unsafe{ptr::write_bytes(work,0,1)};let w=unsafe{&mut*work};let Some((k,noisy,ch))=catalog(&c,w)else{return -1};let mut selected=QecResult::default();let mut dense=QecResult::default();let a=unsafe{nx_qec_exact(c.d,c.l,w.locations.as_ptr(),c.g as u32,w.alts.as_ptr(),k as u32,w.selected.as_mut_ptr(),(2*states) as u32,w.selected_decisions.as_mut_ptr(),synd as u32,&mut selected)};if a!=0{return a}let b=unsafe{nx_qec_exact_dense(c.d,c.l,w.locations.as_ptr(),c.g as u32,w.alts.as_ptr(),k as u32,w.dense.as_mut_ptr(),(2*states) as u32,w.dense_decisions.as_mut_ptr(),synd as u32,&mut dense)};if b!=0{return b}
 if selected.denominator!=dense.denominator||selected.failure!=dense.failure||selected.support!=dense.support||selected.transitions!=dense.transitions||selected.grouped_terms!=dense.grouped_terms||w.selected[..states]!=w.dense[..states]||w.selected_decisions[..synd]!=w.dense_decisions[..synd]{return -5}
 let mut mh=FNV;for q in &w.selected[..states]{mh=hash(hash(mh,&q.lo.to_le_bytes()),&q.hi.to_le_bytes())}let dh=hash(FNV,&w.selected_decisions[..synd]);let sh=hash(FNV,s);let receipt=CircuitReceipt{version:1,qubits:c.q,gates:c.g as u32,measurements:c.m,detector_bits:c.d,logical_bits:c.l,locations:c.g as u32,alts:k as u32,states:states as u32,syndromes:synd as u32,support:selected.support,ideal_check_mask:ideal_mask,selected_visits:selected.state_visits,dense_visits:dense.state_visits,selected_transitions:selected.transitions,dense_transitions:dense.transitions,grouped_terms:selected.grouped_terms,noisy_locations:noisy,reserved:[0;2],denominator:selected.denominator,failure:selected.failure,mass_hash:mh,decision_hash:dh,source_hash:sh,catalog_hash:ch};unsafe{out.write(receipt);ptr::copy_nonoverlapping(w.selected_decisions.as_ptr(),decisions,synd)};0
}

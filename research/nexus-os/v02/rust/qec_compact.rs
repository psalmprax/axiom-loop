//! Host compact exact independent categorical decoder; output only nonzero masses.
//! Same parity-XOR model and integer budget as NEXUS-QOS, no hardware claim.
use std::collections::{BTreeMap,HashMap};
use std::slice;
const CAP:usize=4096;
const WORK:usize=4_000_000;
#[repr(C)]#[derive(Clone,Copy)] pub struct Loc { pub offset:u32,pub len:u32,pub denominator:u64 }
#[repr(C)]#[derive(Clone,Copy)] pub struct Alt {pub mask:u64,pub weight:u64}
#[repr(C)]#[derive(Clone,Copy)] pub struct Mass {pub mask:u64,pub lo:u64,pub hi:u64}
#[repr(C)]#[derive(Clone,Copy)] pub struct Decision {pub syndrome:u64,pub logical:u64}
#[repr(C)]#[derive(Clone,Copy)] pub struct Out {pub den_lo:u64,pub den_hi:u64,pub fail_lo:u64,pub fail_hi:u64,pub support:u32,pub decisions:u32,pub visits:u32,pub transitions:u32}
fn bits(a:u128)->(u64,u64){(a as u64,(a>>64) as u64)}
fn compute(d:u32,k:u32,ls:&[Loc],alts:&[Alt])->Result<(Vec<Mass>,Vec<Decision>,Out),i32>{
 if d>30||k==0||k>4||ls.is_empty()||ls.len()>64||alts.len()>2048{return Err(-1)}
 let dm=(1u64<<d)-1;
 let mut p:HashMap<u64,u128>=HashMap::from([(0,1)]);
 let(mut den,mut offset,mut visits,mut work)=(1u128,0usize,0usize,0usize);
 for l in ls {
   let n=l.len as usize;
   if l.denominator==0||n>64||l.offset as usize!=offset||offset+n>alts.len(){return Err(-1)}
   let mut opt:HashMap<u64,u128>=HashMap::new();let mut total=0u128;
   for a in &alts[offset..offset+n]{
      if a.mask>=(1u64<<(d+k)){return Err(-1)}
      total+=a.weight as u128;
      if total>l.denominator as u128{return Err(-1)}
      *opt.entry(a.mask).or_default()+=a.weight as u128;
   }
   *opt.entry(0).or_default()+=l.denominator as u128-total;
   opt.retain(|_,w|*w!=0);offset+=n;
   den=den.checked_mul(l.denominator as u128).ok_or(-2)?;
   visits+=p.len();work+=p.len()*opt.len();if work>WORK{return Err(-3)}
   let mut q=HashMap::<u64,u128>::with_capacity((p.len()*opt.len()).min(CAP));
   for (&x,&w) in &p{for (&y,&v) in &opt{
      let add=w.checked_mul(v).ok_or(-2)?;
      let z=q.entry(x^y).or_default();
      *z=z.checked_add(add).ok_or(-2)?;
   }}
   if q.len()>CAP{return Err(-3)}p=q;
 }
 if offset!=alts.len(){return Err(-1)}
 let mut rows:Vec<_>=p.iter().map(|(&m,&w)|{let(lo,hi)=bits(w);Mass{mask:m,lo,hi}}).collect();
 rows.sort_unstable_by_key(|r|r.mask);
 let(mut sum,mut success)=(0u128,0u128);
 let mut best=BTreeMap::<u64,(u128,u64)>::new();
 for (&m,&w) in &p{
    sum=sum.checked_add(w).ok_or(-2)?;
    let (s,l)=(m&dm,m>>d);
    let b=best.entry(s).or_insert((0,0));
    if w>b.0 || w==b.0&&l<b.1{*b=(w,l)}
 }
 if sum!=den{return Err(-2)}
 let decisions:Vec<_>=best.iter().map(|(&s,&(w,l))|{success+=w;Decision{syndrome:s,logical:l}}).collect();
 let(dl,dh)=bits(den);let(fl,fh)=bits(den-success);
 let out=Out{den_lo:dl,den_hi:dh,fail_lo:fl,fail_hi:fh,support:rows.len() as u32,decisions:decisions.len() as u32,visits:visits as u32,transitions:work as u32};
 Ok((rows,decisions,out))
}
fn region<T>(p:*const T,n:usize)->Option<(usize,usize)>{
 let a=p as usize;if a==0||a%std::mem::align_of::<T>()!=0{return None}
 let len=n.checked_mul(std::mem::size_of::<T>())?;
 if len>isize::MAX as usize{return None}Some((a,a.checked_add(len)?))
}
/// # Safety
/// Caller must supply actual allocated valid readable/writable regions for counts.
/// The function rejects overlap, malformed width, invalid mass, over-budget work.
#[no_mangle] pub unsafe extern "C" fn nx_qec_compact(d:u32,k:u32,ls:*const Loc,nl:u32,alts:*const Alt,na:u32,mass:*mut Mass,nm:u32,dec:*mut Decision,nd:u32,out:*mut Out)->i32{
 if nl==0||nl>64||na>2048||nm==0||nm as usize>CAP||nd==0||nd as usize>CAP{return -1}
 let rs=[region(ls,nl as usize),region(alts,na as usize),region(mass,nm as usize),region(dec,nd as usize),region(out,1)];
 if rs.iter().any(|r|r.is_none()){return -4}
 let v=rs.map(|x|x.unwrap());
 for i in 0..v.len(){for j in i+1..v.len(){if v[i].0<v[j].1&&v[j].0<v[i].1{return -4}}}
 match compute(d,k,slice::from_raw_parts(ls,nl as usize),slice::from_raw_parts(alts,na as usize)){
   Err(code)=>code,
   Ok((a,b,c))=>{if a.len()>nm as usize||b.len()>nd as usize{return -3}
      std::ptr::copy_nonoverlapping(a.as_ptr(),mass,a.len());std::ptr::copy_nonoverlapping(b.as_ptr(),dec,b.len());out.write(c);0}
 }
}
#[cfg(test)]mod tests{use super::*;
 #[test]fn wide_and_tie(){let ls=[Loc{offset:0,len:2,denominator:4}];let alt=[Alt{mask:1<<24,weight:1},Alt{mask:7,weight:2}];let(m,d,o)=compute(24,1,&ls,&alt).unwrap();assert_eq!(m.len(),3);assert_eq!(d[0].logical,0);assert_eq!(o.fail_lo,1);}
 #[test]fn invalid(){assert!(compute(31,1,&[],&[]).is_err());assert!(compute(2,1,&[Loc{offset:0,len:1,denominator:2}],&[Alt{mask:8,weight:1}]).is_err());assert!(compute(2,1,&[Loc{offset:0,len:1,denominator:1}],&[Alt{mask:3,weight:2}]).is_err());}
}

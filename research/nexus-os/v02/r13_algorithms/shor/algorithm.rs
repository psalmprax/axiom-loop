//! Bounded educational Shor period-finding with exact coherent permutation state
//! and floating-point inverse QFT; deterministic distribution, not hardware.
const SCALE:i64=1_000_000_000;
const PI:f64=3.14159265358979323846264338327950288;
fn gcd(mut a:u32,mut b:u32)->u32{while b!=0{let r=a%b;a=b;b=r;}a}
fn powmod(mut a:u32,mut b:u32,n:u32)->u32{let mut p=1;while b>0{if b&1!=0{p=p*a%n;}a=a*a%n;b>>=1;}p}
// Inputs reduced to [0,2pi), then [-pi,pi]. Taylor 17 terms: absolute error <2e-16.
fn trig(k:usize,m:usize)->(f64,f64){
 let mut x=2.0*PI*(k%m) as f64/m as f64;
 if x>PI{x-=2.0*PI}
 let (mut c,mut s,mut ct,mut st)=(1.0,x,1.0,x);
 let x2=x*x;
 for i in 1..18{let j=(2*i) as f64;ct *= -x2/(j*(j-1.0));st *= -x2/(j*(j+1.0));c+=ct;s+=st;}
 (c,-s)
}
// Exact controlled finite modular permutation over full work register.
// Sparse coherent amplitude state: each of M phase basis rows has one work
// register basis state, equal amplitude 1/sqrt(M). Controlled multiplications
// preserve this representation; no branch is measured or discarded.
fn prepare(n:u32,a:u32,m:usize)->[usize;64]{
 let mut state=[1usize;64];
 let mut factor=a;
 for bit in 0..m.trailing_zeros(){
  for x in 0..m{if x&(1usize<<bit)!=0{
   let y=state[x] as u32;
   state[x]=if y<n {(factor*y%n) as usize}else{y as usize};
  }}
  factor=factor*factor%n;
 }
 state
}
// Group the exact sparse coherent support into arithmetic progressions.
// For a group x=start+j*stride, its inverse-QFT amplitude is a unit
// phase times sum_j exp(-2pi*i*y*j*stride/M). Its squared norm is
// independent of start, so equal (stride,count) groups share the sum.
// A singleton has stride zero. Every original row is checked; if a
// progression invariant fails, the candidate refuses rather than omits it.
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
pub struct WorkCounts {
 pub reference_phase_terms:u32,
 pub grouped_phase_terms:u32,
 pub nonempty_work_groups:u32,
 pub shared_group_classes:u32,
}
pub(crate) fn qft_with_counts(n:u32,a:u32,m:usize)->Result<([f64;64],WorkCounts),u32>{
 let work=prepare(n,a,m);
 let mut first=[usize::MAX;32];
 let mut stride=[0usize;32];let mut len=[0usize;32];
 for x in 0..m{
  let w=work[x];
  match len[w] {
   0=>first[w]=x,
   1=>stride[w]=x-first[w],
   k=>if first[w]+k*stride[w]!=x{return Err(3)},
  }
  len[w]+=1;
 }
 let mut classes=[(0usize,0usize,0usize);32];let mut nc=0usize;let mut ng=0usize;
 for w in 0..n as usize{
  if len[w]==0{continue}
  ng+=1;
  let key=(stride[w],len[w]);
  let mut found=false;
  for c in &mut classes[..nc]{
   if (c.0,c.1)==key{c.2+=1;found=true;break;}
  }
  if !found{classes[nc]=(key.0,key.1,1);nc+=1;}
 }
 if classes[..nc].iter().map(|&(_,l,c)|l*c).sum::<usize>()!=m{return Err(3)}
 let mut roots=[(0.0,0.0);64];
 for k in 0..m{roots[k]=trig(k,m);}
 let mut out=[0.0;64];
 let mut nterms=0u32;
 for y in 0..m{
  let mut mass=0.0;
  for &(s,l,c) in &classes[..nc]{
   let(mut re,mut im)=(0.0,0.0);
   let step=(y*s)%m;
   let mut index=0;
   for _ in 0..l{
    let (cr,si)=roots[index];re+=cr;im+=si;
    index+=step;if index>=m{index-=m;}
   }
   mass+=(re*re+im*im)*c as f64;
   nterms+=l as u32;
  }
  out[y]=mass/(m*m) as f64;
 }
 Ok((out,WorkCounts{reference_phase_terms:(m*m) as u32,grouped_phase_terms:nterms,
 nonempty_work_groups:ng as u32,shared_group_classes:nc as u32}))
}
// Continued-fraction convergents of y/M, followed by modular order proof.
// No brute-force fallback to an unrelated classical factor search.
fn reconstruct(y:u32,m:u32,a:u32,n:u32)->u32{
 let(mut p,mut q)=(y,m);
 let(mut km2,mut km1)=(1u32,0u32);
 while q!=0{
  let f=p/q;let k=f*km1+km2;let rem=p%q;
  if k>=n {break;}
  if k>1 && powmod(a,k,n)==1{
   // Remove prime factors from candidate order, proving minimality.
   let mut r=k;let mut d=2;
   while d<r {if r%d==0&&powmod(a,r/d,n)==1{r/=d}else{d+=1;}}
   return r
  }
  km2=km1;km1=k;p=q;q=rem;
 }
 0
}
fn factors(a:u32,r:u32,n:u32)->(u32,u32){
 if r==0||r%2!=0{return(0,0)}
 let t=powmod(a,r/2,n);
 if t==1||t==n-1{return(0,0)}
 let p=gcd(t-1,n);let q=gcd(t+1,n);
 if p>1 && p<n && q>1 && q<n && p*q==n{(p.min(q),p.max(q))}else{(0,0)}
}
// args [composite N, coprime base a, phase width t]. Bounds intentionally small.
// [N,a,t,M,mode,mode_prob_ppb,best_verified_phase,best_phase_prob_ppb,
//  verified_order,p,q,order_mass_ppb,factor_mass_ppb,total_mass_ppb,
//  work_bits,support_nonzero_bins], count16. best_verified_phase=-1 when none.
pub fn shor_opt(args:&[u32])->Result<([i64;16],usize),u32>{
 if args.len()!=3{return Err(1)}
 let(n,a,t)=(args[0],args[1],args[2]);
 if !matches!(n,15|21)||a<2||a>=n||gcd(a,n)!=1||!(4..=6).contains(&t){return Err(2)}
 let m=1usize<<t;
 let(probs,_)=qft_with_counts(n,a,m)?;
 let(mut mode,mut best,mut order,mut fac)=(0usize,usize::MAX,0u32,(0u32,0u32));
 let(mut om,mut fm,mut total)=(0.0,0.0,0.0);let mut support = 0i64;
 for y in 0..m{
  let p=probs[y];total+=p;
  if p>1e-14{support+=1;}
  if p>probs[mode]+1e-14{mode=y;}
  let r=reconstruct(y as u32,m as u32,a,n);
  if r!=0{
   om+=p;
   let f=factors(a,r,n);
   if f.0!=0 {fm+=p;}
   if p>1e-14&&(best==usize::MAX || (f.0!=0&&fac.0==0) || ((f.0!=0)==(fac.0!=0)&&p>probs[best]+1e-14)){
    best=y;order=r;fac=f;
   }
  }
 }
 if total<0.999999999||total>1.000000001{return Err(3)}
 fn ppb(p:f64)->i64{(p*SCALE as f64+0.5) as i64}
 let (phase,bp)=if best==usize::MAX{(-1,0)}else{(best as i64,ppb(probs[best]))};
 Ok(([n as i64,a as i64,t as i64,m as i64,mode as i64,ppb(probs[mode]),phase,bp,order as i64,fac.0 as i64,fac.1 as i64,
  ppb(om),ppb(fm),ppb(total),(32-(n-1).leading_zeros()) as i64,support],16))
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test] fn known(){
  let(v,k)=shor_opt(&[15,2,4]).unwrap();assert_eq!(k,16);assert_eq!(&v[8..14],&[4,3,5,500000000,500000000,1000000000]);
  let(v,_)=shor_opt(&[15,4,5]).unwrap();assert_eq!(&v[8..11],&[2,3,5]);assert_eq!(v[12],500000000);
 }
 #[test]fn refuse(){for x in [&[][..],&[15,3,5],&[21,2,7],&[17,2,4],&[21,1,4],&[21,21,5]]{assert!(shor_opt(x).is_err());}}
 #[test]fn permutation(){for &(n,a) in &[(15,2),(21,2),(21,5)]{
 let p=prepare(n,a,64);for x in 0..64{assert_eq!(p[x] as u32,powmod(a,x as u32,n));}
 }}
}

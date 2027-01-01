//! Bounded exact Grover amplitude amplification, no_std-compatible.
//! All amplitudes represented by common-scaled signed integers. Phase oracle
//! negates marked basis states; diffuser multiplies all by N while applying
//! exact (2*mean - a). Normalization checked each round; no floating point,
//! heap, analytic shortcut or physical quantum-speed claim.
const NMAX:usize=64;const SCALE:u64=1_000_000_000;
/// Integer nearest rounding of num*1e9/den without overflowing u128.
fn ppb(num:u128,den:u128)->Option<i64>{
 if den==0||num>den{return None}let mut q=0u64;let mut r=0u128;
 // Binary long multiplication/division, maintaining remainder r<den.
 for i in (0..30).rev(){q*=2;if r>=den-r{r-=den-r;q+=1}else{r+=r}
 if SCALE&(1u64<<i)!=0{if r>=den-num{r-=den-num;q+=1}else{r+=num}}}
 if r>=den-r{q+=1}if q>SCALE{return None}Some(q as i64)
}
fn norm(a:&[i128])->Option<u128>{let mut s=0u128;for &v in a{s=s.checked_add(v.checked_mul(v)? as u128)?}Some(s)}
fn choose(n:usize,k:usize)->Option<u128>{if k>n{return Some(0)}let k=k.min(n-k);let mut v=1u128;for j in 1..=k{v=v.checked_mul((n+1-j) as u128)?/(j as u128)}Some(v)}
fn classical(n:usize,k:usize,q:usize)->Option<i64>{let q=q.min(n);let den=choose(n,q)?;let miss=choose(n-k,q)?;ppb(den.checked_sub(miss)?,den)}
/// args = [qubits,iterations,marked_count,distinct marked indices...]
/// q=1..6 (N≤64); iterations=0..10; nonempty distinct marks, k≤N.
/// Status 1 malformed/domain, 2 checked arithmetic/normalization failure.
/// Successful fields: N,K,iterations,oracle calls, marked ppb, unmarked ppb,
/// best index/ppb, first marked index/ppb, first unmarked index/ppb (-1,0 if
/// absent), uniform marked ppb, classical Q without-replacement success ppb,
/// classical Q+1 success ppb, count of checked norms (including initial).
pub fn grover(args:&[u32])->Result<([i64;16],usize),u32>{
 if args.len()<4{return Err(1)}let q=args[0];let rounds=args[1] as usize;let k=args[2] as usize;
 if !(1..=6).contains(&q)||rounds>10{return Err(1)}let n=1usize<<q;if k==0||k>n||args.len()!=3+k{return Err(1)}
 let mut marks=[false;NMAX];for &m in &args[3..]{let i=m as usize;if i>=n||marks[i]{return Err(1)}marks[i]=true}
 let mut amp=[0i128;NMAX];amp[..n].fill(1);let mut expected=n as u128;if norm(&amp[..n])!=Some(expected){return Err(2)}
 for _ in 0..rounds{
  // Boolean phase oracle evaluated for each computational basis label.
  for i in 0..n{if marks[i]{amp[i]=amp[i].checked_neg().ok_or(2u32)?}}
  let mut sum=0i128;for &a in &amp[..n]{sum=sum.checked_add(a).ok_or(2u32)?}let twice=sum.checked_mul(2).ok_or(2u32)?;
  // N * (2 mean(a) - a_i), exact scaled Grover diffuser.
  for a in &mut amp[..n]{*a=twice.checked_sub(a.checked_mul(n as i128).ok_or(2u32)?).ok_or(2u32)?}
  expected=expected.checked_mul(n as u128).and_then(|v|v.checked_mul(n as u128)).ok_or(2u32)?;if norm(&amp[..n])!=Some(expected){return Err(2)}
 }
 let mut marked=0u128;let mut best=0usize;let mut best_mass=0u128;let mut first_m=None;let mut first_u=None;let mut first_m_mass=0u128;let mut first_u_mass=0u128;
 for i in 0..n{let mass=amp[i].checked_mul(amp[i]).ok_or(2u32)? as u128;if marks[i]{marked=marked.checked_add(mass).ok_or(2u32)?;if first_m.is_none(){first_m=Some(i);first_m_mass=mass}}else if first_u.is_none(){first_u=Some(i);first_u_mass=mass}if mass>best_mass{best=i;best_mass=mass}}
 let p=|v|ppb(v,expected).ok_or(2u32);let unmarked=expected.checked_sub(marked).ok_or(2u32)?;
 Ok(([n as i64,k as i64,rounds as i64,rounds as i64,p(marked)?,p(unmarked)?,best as i64,p(best_mass)?,first_m.ok_or(2u32)? as i64,p(first_m_mass)?,first_u.map_or(-1,|i|i as i64),p(first_u_mass)?,ppb(k as u128,n as u128).ok_or(2u32)?,classical(n,k,rounds).ok_or(2u32)?,classical(n,k,rounds+1).ok_or(2u32)?,(rounds+1) as i64],16))
}
#[cfg(test)]mod tests{use super::*;
 #[test]fn known(){let (v,_)=grover(&[2,1,1,3]).unwrap();assert_eq!((v[4],v[6],v[7]),(1_000_000_000,3,1_000_000_000));let (v,_)=grover(&[3,0,2,1,4]).unwrap();assert_eq!((v[4],v[5],v[13],v[14]),(250_000_000,750_000_000,0,250_000_000));}
 #[test]fn maximal(){let (v,_)=grover(&[6,10,1,63]).unwrap();assert_eq!(v[4]+v[5],1_000_000_000);assert_eq!(v[15],11);assert_eq!(v[6],63)}
 #[test]fn bounds(){for a in [&[][..],&[0,1,1,0],&[7,1,1,0],&[1,11,1,0],&[1,1,0,0],&[1,1,2,0,0],&[1,1,1,2],&[1,1,1,1,0]]{assert_eq!(grover(a),Err(1))}}
}

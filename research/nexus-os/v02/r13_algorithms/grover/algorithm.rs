//! R13 exact permutation-symmetry quotient of bounded Grover R12.
//! No approximation: uniform initialization, Boolean phase oracle and global
//! diffuser preserve separate permutation symmetries of marked/unmarked labels.
//! Two aggregate coordinates carry exactly the same per-label amplitudes.
const NMAX:usize=64;const SCALE:u64=1_000_000_000;
fn ppb(num:u128,den:u128)->Option<i64>{
 if den==0||num>den{return None}
 // Checked fast path; exact long division for large common-scaled norms.
 if let Some(v)=num.checked_mul(SCALE as u128){let q=v/den;let r=v%den;let y=q+u128::from(r>=den-r);return if y<=SCALE as u128{Some(y as i64)}else{None}}
 let mut q=0u64;let mut r=0u128;for i in (0..30).rev(){q*=2;if r>=den-r{r-=den-r;q+=1}else{r+=r}if SCALE&(1u64<<i)!=0{if r>=den-num{r-=den-num;q+=1}else{r+=num}}}if r>=den-r{q+=1}if q>SCALE{return None}Some(q as i64)
}
fn square(a:i128)->Option<u128>{a.checked_mul(a).map(|v|v as u128)}
fn norm(a:i128,b:i128,k:usize,n:usize)->Option<u128>{square(a)?.checked_mul(k as u128)?.checked_add(square(b)?.checked_mul((n-k) as u128)?)}
fn choose(n:usize,k:usize)->Option<u128>{if k>n{return Some(0)}let k=k.min(n-k);let mut v=1u128;for j in 1..=k{v=v.checked_mul((n+1-j) as u128)?/(j as u128)}Some(v)}
fn classical(n:usize,k:usize,q:usize)->Option<i64>{let q=q.min(n);let den=choose(n,q)?;let miss=choose(n-k,q)?;ppb(den.checked_sub(miss)?,den)}
/// Same R12 ABI, output fields and refusal codes. Gate/oracle query semantics
/// unchanged; only the known symmetric simulator representation is reduced.
pub fn grover_opt(args:&[u32])->Result<([i64;16],usize),u32>{
 if args.len()<4{return Err(1)}let q=args[0];let rounds=args[1] as usize;let k=args[2] as usize;if !(1..=6).contains(&q)||rounds>10{return Err(1)}let n=1usize<<q;if k==0||k>n||args.len()!=3+k{return Err(1)}
 let mut marks=0u64;let mut first_m=NMAX;for &m in &args[3..]{let i=m as usize;if i>=n||marks&(1u64<<i)!=0{return Err(1)}marks|=1u64<<i;first_m=first_m.min(i)}
 let first_u=if k==n{None}else{Some((!marks).trailing_zeros() as usize)};
 // A,B are common-scaled per-basis amplitudes in the two classes, not
 // normalized aggregate amplitudes. An absent class carries exactly zero.
 let mut a=1i128;let mut b=if k==n{0i128}else{1};let mut expected=n as u128;if norm(a,b,k,n)!=Some(expected){return Err(2)}
 for _ in 0..rounds{
  // Phase oracle turns A -> -A; mean numerator = -k A+(N-k) B.
  let sum=b.checked_mul((n-k) as i128).and_then(|v|v.checked_sub(a.checked_mul(k as i128)?)).ok_or(2u32)?;let two=sum.checked_mul(2).ok_or(2u32)?;
  // Same N-scaled diffuser as R12: A'=2 sum+N A, B'=2 sum-N B.
  a=two.checked_add(a.checked_mul(n as i128).ok_or(2u32)?).ok_or(2u32)?;
  b=if k==n{0}else{two.checked_sub(b.checked_mul(n as i128).ok_or(2u32)?).ok_or(2u32)?};
  expected=expected.checked_mul(n as u128).and_then(|v|v.checked_mul(n as u128)).ok_or(2u32)?;if norm(a,b,k,n)!=Some(expected){return Err(2)}
 }
 let am=square(a).ok_or(2u32)?;let bm=square(b).ok_or(2u32)?;let marked=am.checked_mul(k as u128).ok_or(2u32)?;let unmarked=bm.checked_mul((n-k) as u128).ok_or(2u32)?;
 if marked.checked_add(unmarked)!=Some(expected){return Err(2)}
 let(best,best_mass)=if k==n||am>bm{(first_m,am)}else if bm>am{(first_u.ok_or(2u32)?,bm)}else{(0,am)};let p=|v|ppb(v,expected).ok_or(2u32);
 Ok(([n as i64,k as i64,rounds as i64,rounds as i64,p(marked)?,p(unmarked)?,best as i64,p(best_mass)?,first_m as i64,p(am)?,first_u.map_or(-1,|i|i as i64),p(bm)?,ppb(k as u128,n as u128).ok_or(2u32)?,classical(n,k,rounds).ok_or(2u32)?,classical(n,k,rounds+1).ok_or(2u32)?,(rounds+1) as i64],16))
}
#[cfg(test)]mod tests{use super::*;
 #[test]fn known_and_ties(){let(v,_)=grover_opt(&[2,1,1,3]).unwrap();assert_eq!((v[4],v[6],v[7]),(1_000_000_000,3,1_000_000_000));let(v,_)=grover_opt(&[3,0,2,7,5]).unwrap();assert_eq!((v[6],v[8],v[10]),(0,5,0));let(v,_)=grover_opt(&[1,10,2,1,0]).unwrap();assert_eq!((v[4],v[6],v[10],v[11]),(1_000_000_000,0,-1,0));}
 #[test]fn maximal(){let(v,_)=grover_opt(&[6,10,1,63]).unwrap();assert_eq!(v[4]+v[5],1_000_000_000);assert_eq!(v[15],11);assert_eq!(v[6],63)}
 #[test]fn bounds(){for a in [&[][..],&[0,1,1,0],&[7,1,1,0],&[1,11,1,0],&[1,1,0,0],&[1,1,2,0,0],&[1,1,1,2],&[1,1,1,1,0]]{assert_eq!(grover_opt(a),Err(1))}}
 #[test]fn overflow_ratio(){let d=1u128<<126;assert_eq!(ppb(d,d),Some(1_000_000_000));assert_eq!(ppb(d/2,d),Some(500_000_000));assert_eq!(ppb(d-1,d),Some(1_000_000_000));assert_eq!(ppb(1,d),Some(0));assert_eq!(ppb(1,0),None);assert_eq!(ppb(2,1),None);}
}

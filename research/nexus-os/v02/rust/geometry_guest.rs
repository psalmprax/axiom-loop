//! Bounded exact guest contraction. Scalar only; no SIMD guest-state assumption.
use core::{mem::{size_of,align_of},slice};
const N:usize=8;const MAX:i64=1_000_000;const SRC:u32=4096;
#[repr(C)]
#[derive(Clone,Copy,Debug)]
pub struct NxGeoGuest{
 pub rows:u32,pub cols:u32,pub batch:u32,pub route:u32,pub classes:u32,pub nnz:u32,
 pub dense_products:u32,pub routed_products:u32,pub plan_words:u32,pub setup_probes:u32,
 pub reserved:[u32;2],pub values:[i64;64],
}
const _: [();560]=[();size_of::<NxGeoGuest>()];
struct Parser<'a>{s:&'a[u8],i:usize}
impl<'a> Parser<'a>{
 fn skip(&mut self){while self.i<self.s.len()&&matches!(self.s[self.i],b' '|b'\t'|b'\r'|b'\n'){self.i+=1}}
 fn token(&mut self)->Option<&'a[u8]>{self.skip();let a=self.i;while self.i<self.s.len()&&!matches!(self.s[self.i],b' '|b'\t'|b'\r'|b'\n'){self.i+=1}if a==self.i{None}else{Some(&self.s[a..self.i])}}
 fn int(&mut self)->Option<i32>{let t=self.token()?;let mut z=0i64;let neg=t[0]==b'-';let start=usize::from(neg);if start==t.len()||t.len()-start>7{return None}for &b in &t[start..]{if !b.is_ascii_digit(){return None}z=z*10+i64::from(b-b'0');if z>MAX{return None}}Some(if neg{-z as i32}else{z as i32})}
 fn dim(&mut self)->Option<usize>{let x=self.int()?;if !(1..=N as i32).contains(&x){None}else{Some(x as usize)}}
}
fn gcd(mut a:u32,mut b:u32,p:&mut u32)->u32{while b!=0{let r=a%b;a=b;b=r;*p+=1}a}
fn run(src:&[u8])->Option<NxGeoGuest>{
 let mut p=Parser{s:src,i:0};if p.token()?!=b"geo"{return None}let m=p.dim()?;let n=p.dim()?;let b=p.dim()?;
 let mut w=[[0i32;N];N];let mut x=[[0i32;N];N];
 for row in &mut w[..m]{for v in &mut row[..n]{*v=p.int()?}}
 for row in &mut x[..b]{for v in &mut row[..n]{*v=p.int()?}}
 if p.token().is_some(){return None}
 let mut basis=[[0i32;N];N];let mut scales=[0i32;N];let mut map=[0usize;N];let mut k=0usize;let mut nnz=0usize;let mut probes=0u32;
 if b>=4{for i in 0..m{let mut g=0u32;let mut sign=1;let mut seen=false;for &v in &w[i][..n]{probes+=1;if !seen&&v!=0{sign=if v<0{-1}else{1};seen=true}g=gcd(g,v.unsigned_abs(),&mut probes)}
 let scale=sign*g as i32;let mut norm=[0i32;N];for j in 0..n{probes+=1;norm[j]=if scale==0{0}else{w[i][j]/scale}}
 let mut found=None;for c in 0..k{let mut eq=true;for j in 0..n{probes+=1;if basis[c][j]!=norm[j]{eq=false;break}}if eq{found=Some(c);break}}
 let c=match found{Some(c)=>c,None=>{basis[k]=norm;nnz+=norm[..n].iter().filter(|&&v|v!=0).count();k+=1;k-1}};map[i]=c;scales[i]=scale;}
 for i in 0..m{for j in 0..n{probes+=1;if i64::from(scales[i])*i64::from(basis[map[i]][j])!=i64::from(w[i][j]){return None}}}}
 let dense=m*n;let mut route=0u32;let mut cost=dense;let mut words=8+dense;
 if k>0{for (r,c,z) in [(1,k*n+m,8+2*m+k*n),(2,nnz+m,8+2*m+k+1+2*nnz)]{if z<8+dense&&c<dense&&10*(probes as usize+b*c)<=9*b*dense&&(route==0||c<cost||c==cost&&z<words){route=r;cost=c;words=z;}}}
 let mut out=NxGeoGuest{rows:m as u32,cols:n as u32,batch:b as u32,route,classes:if route==0{m as u32}else{k as u32},nnz:if route==0{w[..m].iter().map(|r|r[..n].iter().filter(|&&v|v!=0).count() as u32).sum()}else{nnz as u32},dense_products:(b*dense) as u32,routed_products:(b*cost) as u32,plan_words:words as u32,setup_probes:probes,reserved:[0;2],values:[0;64]};
 // The route-2 loop skips zero coefficients; its fixed arrays are scratch,
 // not a stored CSR plan. plan_words is the equivalent serialized plan size.
 for t in 0..b{let mut q=[0i64;N];if route!=0{for c in 0..k{for j in 0..n{if route!=2||basis[c][j]!=0{q[c]+=i64::from(basis[c][j])*i64::from(x[t][j]);}}}}
 for i in 0..m{let ans=if route==0{let mut d=0i64;for j in 0..n{d+=i64::from(w[i][j])*i64::from(x[t][j]);}d}else{q[map[i]]*i64::from(scales[i])};
 // Always independent dense replay before publication. Arithmetic work fields
 // describe selected contraction only, not the additional safety oracle.
 let mut reference=0i64;for j in 0..n{reference+=i64::from(w[i][j])*i64::from(x[t][j])}if reference!=ans{return None}out.values[t*m+i]=ans;}}
 Some(out)
}
/// Caller owns valid, disjoint source and aligned output buffers. Returns 0
/// on success, otherwise output untouched. No untrusted raw pointer is accepted
/// without the kernel's own capability/window check before this ABI.
#[no_mangle]pub unsafe extern "C" fn nx_geo_guest(src:*const u8,len:u32,out:*mut NxGeoGuest)->i32{
 if src.is_null()||out.is_null()||len==0||len>SRC||(out as usize)%align_of::<NxGeoGuest>()!=0{return 1}
 let s=unsafe{slice::from_raw_parts(src,len as usize)};match run(s){Some(v)=>{unsafe{out.write(v)}0},None=>2}
}

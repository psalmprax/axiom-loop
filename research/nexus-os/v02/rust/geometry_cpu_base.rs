//! Exact bounded projective-row quotient for integer matrix/tensor contractions.
//! Plan identity is independently verified against original weights; no floats,
//! approximation, allocation, hidden model training, or quantum-speed claim.
use core::{slice,mem::{size_of,align_of}};
const N:usize=64;const B:usize=512;const MAX:i64=1_000_000;
const MAGIC:i32=0x47544331;const HEADER:usize=8;
#[repr(C)]
#[derive(Clone,Copy,Debug,Default)]
pub struct GeoInfo{
 pub version:u32,pub route:u32,pub rows:u32,pub cols:u32,pub classes:u32,pub nnz:u32,
 pub plan_words:u32,pub dense_products:u32,pub routed_products:u32,pub expected_reuses:u32,
 pub setup_probes:u64,
}
const _:[();48]=[();size_of::<GeoInfo>()];
fn dims(m:u32,n:u32,b:u32)->Option<(usize,usize,usize)>{
 if m==0||m>N as u32||n==0||n>N as u32||b==0||b>B as u32{return None}Some((m as usize,n as usize,b as usize))
}
fn valid_i(x:i32)->bool{i64::from(x).abs()<=MAX}
fn gcd(mut a:u32,mut b:u32,count:&mut u64)->u32{while b!=0{let r=a%b;a=b;b=r;*count+=1}a}
#[derive(Clone,Copy)]
struct Description<'a>{route:u32,m:usize,n:usize,k:usize,data:&'a[i32]}
fn parse(p:&[i32])->Option<Description<'_>>{
 if p.len()<HEADER||p[0]!=MAGIC||p[1]!=1{return None}
 let route=u32::try_from(p[2]).ok()?;let m=usize::try_from(p[3]).ok()?;let n=usize::try_from(p[4]).ok()?;
 let k=usize::try_from(p[5]).ok()?;let nnz=usize::try_from(p[6]).ok()?;
 if !(1..=N).contains(&m)||!(1..=N).contains(&n)||k==0||k>m||nnz>k*n||usize::try_from(p[7]).ok()?!=p.len(){return None}
 let data=&p[HEADER..];let needed=match route{0=>{if k!=m{return None}m*n},1=>2*m+k*n,2=>2*m+k+1+2*nnz,_=>return None};
 if needed!=data.len(){return None}
 let mut maxima=[0i64;N];
 if route==0{
   if !data.iter().all(|&x|valid_i(x))||data.iter().filter(|&&x|x!=0).count()!=nnz{return None}
 }else{
   let basis=&data[2*m..];
   if route==1{
     if !basis.iter().all(|&x|valid_i(x))||basis.iter().filter(|&&x|x!=0).count()!=nnz{return None}
     for i in 0..k{maxima[i]=basis[i*n..(i+1)*n].iter().map(|&x|i64::from(x).abs()).max()?;}
   }else{
     let off=&basis[..k+1];let xy=&basis[k+1..];
     if off[0]!=0||off[k]!=nnz as i32{return None}
     for i in 0..k{
       let a=usize::try_from(off[i]).ok()?;let b=usize::try_from(off[i+1]).ok()?;
       if a>b||b>nnz{return None}let mut prev=-1;
       for j in a..b{let c=xy[2*j];let v=xy[2*j+1];if c<=prev||c<0||c>=n as i32||v==0||!valid_i(v){return None}prev=c;maxima[i]=maxima[i].max(i64::from(v).abs());}
     }
   }
   for i in 0..m{let c=usize::try_from(data[2*i]).ok()?;let s=data[2*i+1];if c>=k||!valid_i(s)||maxima[c]*i64::from(s).abs()>MAX{return None}}
 }
 Some(Description{route,m,n,k,data})
}
fn reconstruct(p:Description<'_>,i:usize,j:usize)->i64{
 if p.route==0{return i64::from(p.data[i*p.n+j])}
 let c=p.data[2*i] as usize;let factor=i64::from(p.data[2*i+1]);let basis=&p.data[2*p.m..];
 if p.route==1{return factor*i64::from(basis[c*p.n+j])}
 let off=&basis[..p.k+1];let xy=&basis[p.k+1..];
 for q in off[c] as usize..off[c+1] as usize{if xy[2*q] as usize==j{return factor*i64::from(xy[2*q+1])}}0
}
fn prepare(m:usize,n:usize,w:&[i32],reuse:usize,plan:&mut[i32])->Option<GeoInfo>{
 if w.len()!=m*n||!w.iter().all(|&x|valid_i(x)){return None}
 let mut basis=[[0i32;N];N];let mut map=[0usize;N];let mut scales=[0i32;N];let mut k=0;
 let mut probes=0u64;let mut nnz=0usize;let dense_nnz=w.iter().filter(|&&x|x!=0).count();
 // Skip discovery where amortization cannot justify even reading normalized
 // rows. Baseline plan is exact source copy.
 if reuse>=4{
   for i in 0..m{
     let row=&w[i*n..(i+1)*n];let mut g=0u32;let mut sign=1i32;let mut seen=false;
     for &x in row{probes+=1;if x!=0&&!seen{sign=if x<0{-1}else{1};seen=true}g=gcd(g,x.unsigned_abs(),&mut probes)}
     let scale=if g==0{0}else{sign*(g as i32)};let mut norm=[0i32;N];
     for (j,&x) in row.iter().enumerate(){probes+=1;norm[j]=if scale==0{0}else{x/scale};}
     let mut found=None;
     for c in 0..k{let mut eq=true;for j in 0..n{probes+=1;if basis[c][j]!=norm[j]{eq=false;break}}if eq{found=Some(c);break}}
     let c=match found{Some(c)=>c,None=>{if k>=m{return None}basis[k]=norm;nnz+=norm[..n].iter().filter(|&&x|x!=0).count();k+=1;k-1}};
     map[i]=c;scales[i]=scale;
   }
   // Certify all reconstructed integer entries before plan publication.
   for i in 0..m{for j in 0..n{probes+=1;if i64::from(scales[i])*i64::from(basis[map[i]][j])!=i64::from(w[i*n+j]){return None}}}
 }
 let dense_words=HEADER+m*n;let dense_products=m*n;
 let mut route=0u32;let mut words=dense_words;let mut products=dense_products;
 if k>0{
   for (r,sz,cost) in [(1,HEADER+2*m+k*n,k*n+m),(2,HEADER+2*m+k+1+2*nnz,nnz+m)]{
     // Strict storage and deterministic total-work proxy gate. Setup probes
     // count actual GCD, normalization, exact row comparison and certificate
     // operations. This is not a wall-clock guarantee.
     if sz<dense_words&&cost<dense_products&&10*(probes+reuse as u64*cost as u64)<=9*(reuse*dense_products) as u64
        &&(route==0||cost<products||cost==products&&sz<words){route=r;words=sz;products=cost}
   }
 }
 if plan.len()<words{return None}
 let (stored_k,stored_nnz)=if route==0{(m,dense_nnz)}else{(k,nnz)};
 plan[..HEADER].copy_from_slice(&[MAGIC,1,route as i32,m as i32,n as i32,stored_k as i32,stored_nnz as i32,words as i32]);
 let out=&mut plan[HEADER..words];
 if route==0{out.copy_from_slice(w)}
 else{
   for i in 0..m{out[2*i]=map[i] as i32;out[2*i+1]=scales[i];}
   if route==1{for c in 0..k{out[2*m+c*n..2*m+(c+1)*n].copy_from_slice(&basis[c][..n]);}}
   else{let mut at=0;let start=2*m+k+1;for c in 0..k{out[2*m+c]=at as i32;for j in 0..n{let v=basis[c][j];if v!=0{out[start+2*at]=j as i32;out[start+2*at+1]=v;at+=1}}}out[2*m+k]=at as i32;}
 }
 Some(GeoInfo{version:1,route,rows:m as u32,cols:n as u32,classes:stored_k as u32,nnz:stored_nnz as u32,plan_words:words as u32,
    dense_products:dense_products as u32,routed_products:products as u32,expected_reuses:reuse as u32,setup_probes:probes})
}
fn dot(a:&[i32],x:&[i32])->i64{a.iter().zip(x).map(|(&w,&v)|i64::from(w)*i64::from(v)).sum()}
fn dense(m:usize,n:usize,w:&[i32],x:&[i32],b:usize,y:&mut[i64]){
 for t in 0..b{for i in 0..m{y[t*m+i]=dot(&w[i*n..(i+1)*n],&x[t*n..(t+1)*n]);}}
}
fn execute(p:Description<'_>,x:&[i32],b:usize,y:&mut[i64]){
 if p.route==0{return dense(p.m,p.n,p.data,x,b,y)}
 let basis=&p.data[2*p.m..];let mut vals=[0i64;N];
 for t in 0..b{let v=&x[t*p.n..(t+1)*p.n];
   if p.route==1{for c in 0..p.k{vals[c]=dot(&basis[c*p.n..(c+1)*p.n],v);}}
   else{let off=&basis[..p.k+1];let xy=&basis[p.k+1..];for c in 0..p.k{let mut acc=0i64;for j in off[c] as usize..off[c+1] as usize{acc+=i64::from(xy[2*j+1])*i64::from(v[xy[2*j] as usize]);}vals[c]=acc;}}
   // parse() bounds each reconstructed coefficient by MAX, hence the
   // exact row dot <= N*MAX^2; no overflow after validation.
   for i in 0..p.m{y[t*p.m+i]=vals[p.data[2*i] as usize]*i64::from(p.data[2*i+1]);}
 }
}
fn aligned<T>(p:*const T)->bool{!p.is_null()&&(p as usize)%align_of::<T>()==0}
/// Trusted host buffer ABI: valid owned disjoint ranges. Return 0 success,
/// 1 malformed/budget, 2 invalid contents/plan. On refusal outputs untouched.
#[no_mangle]pub unsafe extern "C" fn nx_geo_prepare(m:u32,n:u32,w:*const i32,wl:u32,reuse:u32,plan:*mut i32,cap:u32,info:*mut GeoInfo)->i32{
 let Some((m,n,r))=dims(m,n,reuse)else{return 1};
 if wl as usize!=m*n||cap==0||cap as usize>HEADER+N*N||!aligned(w)||!aligned(plan)||!aligned(info){return 1}
 let ws=unsafe{slice::from_raw_parts(w,wl as usize)};let p=unsafe{slice::from_raw_parts_mut(plan,cap as usize)};
 match prepare(m,n,ws,r,p){Some(i)=>{unsafe{info.write(i)}0},None=>2}
}
#[no_mangle]pub unsafe extern "C" fn nx_geo_verify(plan:*const i32,pl:u32,w:*const i32,wl:u32)->i32{
 if pl as usize>HEADER+N*N||!aligned(plan)||!aligned(w){return 1}
 let Some(p)=parse(unsafe{slice::from_raw_parts(plan,pl as usize)})else{return 2};
 if wl as usize!=p.m*p.n{return 1}
 let ws=unsafe{slice::from_raw_parts(w,wl as usize)};
 if !ws.iter().enumerate().all(|(i,&v)|reconstruct(p,i/p.n,i%p.n)==i64::from(v)){return 2}0
}
#[no_mangle]pub unsafe extern "C" fn nx_geo_execute(plan:*const i32,pl:u32,x:*const i32,xl:u32,b:u32,y:*mut i64,yl:u32)->i32{
 if pl as usize>HEADER+N*N||b==0||b>B as u32||!aligned(plan)||!aligned(x)||!aligned(y){return 1}
 let Some(p)=parse(unsafe{slice::from_raw_parts(plan,pl as usize)})else{return 2};
 let b=b as usize;if xl as usize!=b*p.n||yl as usize!=b*p.m{return 1}
 let xs=unsafe{slice::from_raw_parts(x,xl as usize)};if !xs.iter().all(|&v|valid_i(v)){return 2}
 execute(p,xs,b,unsafe{slice::from_raw_parts_mut(y,yl as usize)});0
}
#[no_mangle]pub unsafe extern "C" fn nx_geo_dense(m:u32,n:u32,w:*const i32,wl:u32,x:*const i32,xl:u32,b:u32,y:*mut i64,yl:u32)->i32{
 let Some((m,n,b))=dims(m,n,b)else{return 1};
 if wl as usize!=m*n||xl as usize!=b*n||yl as usize!=b*m||!aligned(w)||!aligned(x)||!aligned(y){return 1}
 let ws=unsafe{slice::from_raw_parts(w,wl as usize)};let xs=unsafe{slice::from_raw_parts(x,xl as usize)};
 if !ws.iter().chain(xs).all(|&v|valid_i(v)){return 2}
 dense(m,n,ws,xs,b,unsafe{slice::from_raw_parts_mut(y,yl as usize)});0
}
#[cfg(test)]
mod tests{
 use super::*;
 #[test]fn proportional_sparse(){let m=64;let n=32;let mut w=[0;2048];for i in 0..m{w[i*n]=i as i32-32;w[i*n+3]=2*(i as i32-32)}
 let mut plan=[0;4104];let inf=prepare(m,n,&w,128,&mut plan).unwrap();assert_eq!(inf.route,2);
 let p=parse(&plan[..inf.plan_words as usize]).unwrap();let x=[3;32];let mut a=[0;64];let mut b=[0;64];execute(p,&x,1,&mut a);dense(m,n,&w,&x,1,&mut b);assert_eq!(a,b);}
 #[test]fn low_reuse_refuses(){let mut p=[0;4104];let i=prepare(1,1,&[3],1,&mut p).unwrap();assert_eq!(i.route,0);assert!(parse(&p[..i.plan_words as usize]).is_some());}
}

#[cfg(not(target_os="none"))]
#[path="geometry_cpu.rs"] mod cpu;

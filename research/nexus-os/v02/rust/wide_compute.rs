//! R10 exact bounded wider host contraction. No approximation or hidden narrowing.
use core::{mem::{align_of,size_of},slice};
#[cfg(all(target_arch="x86_64",not(target_os="none")))] use core::arch::x86_64::*;
const MAX:i64=1_000_000;const N:usize=256;const B:usize=512;const MAX_WORK:usize=(N+B)*N;
#[repr(C)]
#[derive(Clone,Copy,Debug)]
pub struct NxWideInfo{
 pub version:u32,pub rows:u32,pub cols:u32,pub batch:u32,pub route:u32,pub packed_cols:u32,
 pub workspace_words:u32,pub required_words:u32,pub cpu_features:u32,pub reserved:u32,
 pub max_dot_abs:u64,pub products:u64,
}
const _:[();56]=[();size_of::<NxWideInfo>()];
#[no_mangle]pub extern "C" fn nx_wide_features()->u32{
 #[cfg(all(target_arch="x86_64",not(target_os="none")))] {u32::from(std::is_x86_feature_detected!("avx2"))}
 #[cfg(not(all(target_arch="x86_64",not(target_os="none"))))] {0}
}
fn valid<T>(ptr:*const T,ln:usize)->Option<(usize,usize)>{let p=ptr as usize;if ptr.is_null()||p%align_of::<T>()!=0{return None}let bytes=ln.checked_mul(size_of::<T>())?;let e=p.checked_add(bytes)?;if bytes>isize::MAX as usize{return None}Some((p,e))}
fn disjoint(a:(usize,usize),b:(usize,usize))->bool{a.0==a.1||b.0==b.1||a.1<=b.0||b.1<=a.0}
fn dot32(w:&[i32],x:&[i32])->i64{w.iter().zip(x).map(|(&a,&b)|i64::from(a)*i64::from(b)).sum()}
#[cfg(all(target_arch="x86_64",not(target_os="none")))]
#[target_feature(enable="avx2")]
unsafe fn dot32x8(w:&[i32],x:&[i32])->i64{let mut acc=_mm256_setzero_si256();let mut j=0;while j+8<=w.len(){let a=unsafe{_mm256_loadu_si256(w.as_ptr().add(j).cast())};let b=unsafe{_mm256_loadu_si256(x.as_ptr().add(j).cast())};acc=_mm256_add_epi64(acc,_mm256_add_epi64(_mm256_mul_epi32(a,b),_mm256_mul_epi32(_mm256_srli_epi64::<32>(a),_mm256_srli_epi64::<32>(b))));j+=8}let mut s=[0i64;4];unsafe{_mm256_storeu_si256(s.as_mut_ptr().cast(),acc)};s.into_iter().sum::<i64>()+dot32(&w[j..],&x[j..])}
#[cfg(all(target_arch="x86_64",not(target_os="none")))]
#[target_feature(enable="avx2")]
unsafe fn dot16x16(w:&[i16],x:&[i16])->i64{
 let mut acc=_mm256_setzero_si256();let mut j=0;while j<w.len(){let a=unsafe{_mm256_loadu_si256(w.as_ptr().add(j).cast())};let b=unsafe{_mm256_loadu_si256(x.as_ptr().add(j).cast())};acc=_mm256_add_epi32(acc,_mm256_madd_epi16(a,b));j+=16}let mut s=[0i32;8];unsafe{_mm256_storeu_si256(s.as_mut_ptr().cast(),acc)};s.into_iter().map(i64::from).sum()
}
fn choose(mode:u32,features:u32,n:usize,work:u64,small:bool,workspace:usize,need:usize)->Option<u32>{let hw=features&1!=0;let can16=hw&&small&&workspace>=need&&n>=16;match mode{0=>Some(if can16&&work>=8192{3}else if hw&&n>=16&&work>=4096{2}else{1}),1=>Some(1),2=>if hw&&n>=8{Some(2)}else{None},3=>if can16{Some(3)}else{None},_=>None}}
fn run(w:&[i32],x:&[i32],y:&mut[i64],m:usize,n:usize,b:usize,route:u32,packed:&mut[i16],stride:usize){
 #[cfg(all(target_arch="x86_64",not(target_os="none")))] if route==3{
   let (wp,xp)=packed.split_at_mut(m*stride);for (dst,src) in wp.chunks_exact_mut(stride).zip(w.chunks_exact(n)){for j in 0..n{dst[j]=src[j] as i16}dst[n..].fill(0)}for (dst,src) in xp.chunks_exact_mut(stride).zip(x.chunks_exact(n)){for j in 0..n{dst[j]=src[j] as i16}dst[n..].fill(0)}
   for t in 0..b{let v=&xp[t*stride..(t+1)*stride];for i in 0..m{y[t*m+i]=unsafe{dot16x16(&wp[i*stride..(i+1)*stride],v)}}}return;
 }
 let _=(packed,stride,route);for t in 0..b{let v=&x[t*n..(t+1)*n];for i in 0..m{let a=&w[i*n..(i+1)*n];
 #[cfg(all(target_arch="x86_64",not(target_os="none")))] if route==2{y[t*m+i]=unsafe{dot32x8(a,v)};continue}
 y[t*m+i]=dot32(a,v);}}
}
/// Caller owns valid mapped pointers, and ABI checks length/alignment/nonoverlap.
/// status0 success, 1 malformed shape/pointer/mode, 2 invalid integer domain,
/// 3 forced route inadmissible. Output/info/workspace unchanged on refusal.
/// route1 scalar exact i64, route2 AVX2 signed i32→i64, route3 AVX2 packed
/// signed i16 pair products with certified total absolute i32 bound.
#[no_mangle]pub unsafe extern "C" fn nx_wide_matmul(m:u32,n:u32,b:u32,w:*const i32,wl:u32,x:*const i32,xl:u32,y:*mut i64,yl:u32,workspace:*mut i16,cap:u32,mode:u32,info:*mut NxWideInfo)->i32{
 let(m,n,b)=(m as usize,n as usize,b as usize);let cap=cap as usize;if m==0||m>N||n==0||n>N||b==0||b>B||wl as usize!=m*n||xl as usize!=b*n||yl as usize!=b*m||cap>MAX_WORK||mode>3{return 1}
 let Some(a)=valid(w,wl as usize)else{return 1};let Some(c)=valid(x,xl as usize)else{return 1};let Some(d)=valid(y,yl as usize)else{return 1};let Some(e)=valid(info,1)else{return 1};let f=if cap==0{(0,0)}else{let Some(f)=valid(workspace,cap)else{return 1};f};let ranges=[a,c,d,e,f];for i in 0..ranges.len(){for j in i+1..ranges.len(){if !disjoint(ranges[i],ranges[j]){return 1}}}
 let ws=unsafe{slice::from_raw_parts(w,wl as usize)};let xs=unsafe{slice::from_raw_parts(x,xl as usize)};let aw=ws.iter().map(|&v|i64::from(v).abs()).max().unwrap_or(0);let ax=xs.iter().map(|&v|i64::from(v).abs()).max().unwrap_or(0);if aw>MAX||ax>MAX{return 2}
 let bound=n as u64*aw as u64*ax as u64;let work=(m*n*b) as u64;let stride=(n+15)&!15;let need=(m+b)*stride;
 // p_i, each pair sum and every intermediate accumulation have absolute
 // value ≤ n*max|W|*max|X| ≤ i32::MAX. This also excludes the madd special
 // case (-32768 * -32768)*2. Padding contributes exact zeros.
 let small=aw<=32767&&ax<=32767&&bound<=i32::MAX as u64;
 let features=nx_wide_features();let Some(route)=choose(mode,features,n,work,small,cap,need)else{return 3};let packed=if route==3{unsafe{slice::from_raw_parts_mut(workspace,need)}}else{&mut[]};let ys=unsafe{slice::from_raw_parts_mut(y,yl as usize)};run(ws,xs,ys,m,n,b,route,packed,stride);
 unsafe{info.write(NxWideInfo{version:1,rows:m as u32,cols:n as u32,batch:b as u32,route,packed_cols:if route==3{stride as u32}else{0},workspace_words:if route==3{need as u32}else{0},required_words:need as u32,cpu_features:features,reserved:0,max_dot_abs:bound,products:work})};0
}
#[cfg(test)]mod tests{use super::*;
 #[test]fn route_policy(){assert_eq!(choose(0,0,64,100000,true,1000,100),Some(1));assert_eq!(choose(2,0,64,100000,true,1000,100),None);assert_eq!(choose(3,1,64,100000,false,1000,100),None);assert_eq!(choose(0,1,64,100000,false,1000,100),Some(2));assert_eq!(choose(0,1,64,100000,true,10,100),Some(2));assert_eq!(choose(0,1,64,100000,true,1000,100),Some(3));}
}

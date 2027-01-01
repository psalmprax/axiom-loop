//! Host CPU exact dispatch. CPU support includes OS AVX register-state support.
use super::*;
#[cfg(target_arch="x86_64")]
use core::arch::x86_64::*;
#[no_mangle]pub extern "C" fn nx_geo_cpu_features()->u32{
 #[cfg(target_arch="x86_64")] {u32::from(std::is_x86_feature_detected!("avx2"))}
 #[cfg(not(target_arch="x86_64"))] {0}
}
#[cfg(target_arch="x86_64")]
#[target_feature(enable="avx2")]
unsafe fn avx2_dot(a:&[i32],x:&[i32])->i64{
 let mut acc=_mm256_setzero_si256();let mut j=0;
 while j+8<=a.len(){let w=unsafe{_mm256_loadu_si256(a.as_ptr().add(j).cast())};let v=unsafe{_mm256_loadu_si256(x.as_ptr().add(j).cast())};
 let even=_mm256_mul_epi32(w,v);let odd=_mm256_mul_epi32(_mm256_srli_epi64::<32>(w),_mm256_srli_epi64::<32>(v));acc=_mm256_add_epi64(acc,_mm256_add_epi64(even,odd));j+=8;}
 let mut lane=[0i64;4];unsafe{_mm256_storeu_si256(lane.as_mut_ptr().cast(),acc)};lane.into_iter().sum::<i64>()+dot(&a[j..],&x[j..])
}
fn select(mode:u32,n:usize,route:u32)->Option<bool>{let available=nx_geo_cpu_features()!=0;match mode{0=>Some(available&&n>=16&&route!=2),1=>Some(false),2=>if available&&n>=8&&route!=2{Some(true)}else{None},_=>None}}
fn selected_dot(a:&[i32],x:&[i32],simd:bool)->i64{
 #[cfg(target_arch="x86_64")] if simd{return unsafe{avx2_dot(a,x)}}
 let _=simd;dot(a,x)
}
fn dense_cpu(m:usize,n:usize,w:&[i32],x:&[i32],b:usize,y:&mut[i64],s:bool){
 for t in 0..b{for i in 0..m{y[t*m+i]=selected_dot(&w[i*n..(i+1)*n],&x[t*n..(t+1)*n],s)}}
}
/// Modes 0 auto, 1 incumbent scalar, 2 require AVX2 (otherwise refusal).
/// ABI status 0 success, 1 malformed/mode, 2 input/plan, 3 unsupported route.
/// No output mutation on refusal. Same range and disjoint-buffer contract as parent.
#[no_mangle]pub unsafe extern "C" fn nx_geo_dense_cpu(m:u32,n:u32,w:*const i32,wl:u32,x:*const i32,xl:u32,b:u32,y:*mut i64,yl:u32,mode:u32)->i32{
 let Some((m,n,b))=dims(m,n,b)else{return 1};if wl as usize!=m*n||xl as usize!=b*n||yl as usize!=b*m||!aligned(w)||!aligned(x)||!aligned(y)||mode>2{return 1}
 let Some(s)=select(mode,n,0)else{return 3};let ws=unsafe{slice::from_raw_parts(w,wl as usize)};let xs=unsafe{slice::from_raw_parts(x,xl as usize)};if !ws.iter().chain(xs).all(|&v|valid_i(v)){return 2}let ys=unsafe{slice::from_raw_parts_mut(y,yl as usize)};
 if s{dense_cpu(m,n,ws,xs,b,ys,s)}else{dense(m,n,ws,xs,b,ys)}0
}
#[no_mangle]pub unsafe extern "C" fn nx_geo_execute_cpu(plan:*const i32,pl:u32,x:*const i32,xl:u32,b:u32,y:*mut i64,yl:u32,mode:u32)->i32{
 if pl as usize>HEADER+N*N||b==0||b>B as u32||!aligned(plan)||!aligned(x)||!aligned(y)||mode>2{return 1}
 let Some(p)=parse(unsafe{slice::from_raw_parts(plan,pl as usize)})else{return 2};let b=b as usize;if xl as usize!=b*p.n||yl as usize!=b*p.m{return 1}
 let Some(s)=select(mode,p.n,p.route)else{return 3};let xs=unsafe{slice::from_raw_parts(x,xl as usize)};if !xs.iter().all(|&v|valid_i(v)){return 2}let ys=unsafe{slice::from_raw_parts_mut(y,yl as usize)};
 if !s{return {execute(p,xs,b,ys);0}}
 if p.route==0{dense_cpu(p.m,p.n,p.data,xs,b,ys,true);return 0}
 let basis=&p.data[2*p.m..];let mut vals=[0i64;N];for t in 0..b{let v=&xs[t*p.n..(t+1)*p.n];for c in 0..p.k{vals[c]=selected_dot(&basis[c*p.n..(c+1)*p.n],v,true)}for i in 0..p.m{ys[t*p.m+i]=vals[p.data[2*i] as usize]*i64::from(p.data[2*i+1])}}0
}

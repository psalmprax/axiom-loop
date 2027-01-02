#![cfg_attr(target_os="none",no_std)]
mod algorithm;
mod baseline;
#[no_mangle]pub unsafe extern "C" fn nx_shor_both(args:*const u32,len:usize,out:*mut i64,which:u32)->u32{
 if args.is_null()||out.is_null()||len!=3||which>1{return 1}
 let a=core::slice::from_raw_parts(args,len);
 let r=if which==0{baseline::shor(a)}else{algorithm::shor_opt(a)};
 match r{Ok((v,k))=>{core::ptr::copy_nonoverlapping(v.as_ptr(),out,k);0},Err(e)=>e}
}
#[no_mangle]pub unsafe extern "C" fn nx_shor_dist(n:u32,a:u32,t:u32,out:*mut f64,counts:*mut u32,which:u32)->u32{
 if out.is_null()||counts.is_null()||which>1{return 1}
 if let Err(e)=algorithm::shor_opt(&[n,a,t]){return e}
 let m=1usize<<t;
 let(p,c)=match algorithm::qft_with_counts(n,a,m){Ok(x)=>x,Err(e)=>return e};
 let p=if which==0{baseline::qft(n,a,m)}else{p};
 core::ptr::copy_nonoverlapping(p.as_ptr(),out,m);
 let vals=[c.reference_phase_terms,c.grouped_phase_terms,c.nonempty_work_groups,c.shared_group_classes];
 core::ptr::copy_nonoverlapping(vals.as_ptr(),counts,4);0
}
#[cfg(target_os="none")]
#[panic_handler]fn panic(_:&core::panic::PanicInfo)->!{loop{}}

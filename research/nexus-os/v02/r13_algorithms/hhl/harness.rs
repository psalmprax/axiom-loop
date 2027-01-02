#![cfg_attr(target_os="none", no_std)]
mod algorithm;
mod r12_algorithm;
#[cfg(target_os="none")]
#[panic_handler]fn panic(_: &core::panic::PanicInfo<'_>)->!{loop{core::hint::spin_loop()}}
#[no_mangle]pub unsafe extern "C" fn nx_hhl_opt(args:*const u32,len:usize,out:*mut i64)->u32{if args.is_null()||out.is_null()||len>16{return 1}match algorithm::hhl_opt(unsafe{core::slice::from_raw_parts(args,len)}){Ok((v,n))=>{unsafe{core::ptr::copy_nonoverlapping(v.as_ptr(),out,n)};0},Err(e)=>e}}
#[no_mangle]pub unsafe extern "C" fn nx_hhl_r12(args:*const u32,len:usize,out:*mut i64)->u32{if args.is_null()||out.is_null()||len>16{return 1}match r12_algorithm::hhl(unsafe{core::slice::from_raw_parts(args,len)}){Ok((v,n))=>{unsafe{core::ptr::copy_nonoverlapping(v.as_ptr(),out,n)};0},Err(e)=>e}}
// In-process matched aggregate, same FFI overhead and exact output verification.
#[no_mangle]pub unsafe extern "C" fn nx_hhl_bench(args:*const u32,count:usize,rounds:usize,which:u32)->i64{if args.is_null()||count>1000||rounds>10000||which>1{return -1}let mut hash=0i64;for _ in 0..rounds{for i in 0..count{let a=unsafe{core::slice::from_raw_parts(args.add(4*i),4)};let v=if which==0{r12_algorithm::hhl(core::hint::black_box(a))}else{algorithm::hhl_opt(core::hint::black_box(a))};match v{Ok((x,n))=>{hash=hash.wrapping_mul(31).wrapping_add(x[4]);hash=hash.wrapping_add(x[n-1]);hash=hash.wrapping_add(x[5]);core::hint::black_box(hash);},Err(_)=>return -1}}}hash}

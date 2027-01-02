#![cfg_attr(target_os="none", no_std)]
#[path="algorithm.rs"]mod algorithm;
#[path="baseline.rs"]mod baseline;
#[cfg(target_os="none")]#[panic_handler]fn panic(_: &core::panic::PanicInfo<'_>)->!{unsafe{core::arch::asm!("ud2",options(noreturn,nostack));}}
unsafe fn call(args:*const u32,n:u32,out:*mut i64,f:fn(&[u32])->Result<([i64;16],usize),u32>)->i32{if args.is_null()||out.is_null()||n>67{return 1}match f(unsafe{core::slice::from_raw_parts(args,n as usize)}){Ok((v,k))=>{unsafe{core::ptr::copy_nonoverlapping(v.as_ptr(),out,k)}0},Err(e)=>e as i32}}
#[no_mangle]pub unsafe extern "C" fn nx_demo_grover_opt(args:*const u32,n:u32,out:*mut i64)->i32{unsafe{call(args,n,out,algorithm::grover_opt)}}
#[no_mangle]pub unsafe extern "C" fn nx_demo_grover_r12(args:*const u32,n:u32,out:*mut i64)->i32{unsafe{call(args,n,out,baseline::grover)}}
// Native repeated complete algorithm evaluations (including input admission,
// arithmetic, output construction). Black-box parameters/output prevent DCE.
#[no_mangle]pub unsafe extern "C" fn nx_grover_batch(args:*const u32,n:u32,out:*mut i64,repeats:u32,opt:u32)->i32{if repeats==0||repeats>1_000_000||opt>1{return 1}let f=if opt==1{algorithm::grover_opt}else{baseline::grover};let args=core::hint::black_box(args);let n=core::hint::black_box(n);for _ in 0..repeats{let status=unsafe{call(core::hint::black_box(args),n,core::hint::black_box(out),f)};if status!=0{return status}core::hint::black_box(out);}0}

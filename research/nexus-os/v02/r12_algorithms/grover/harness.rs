#![cfg_attr(target_os="none", no_std)]
#[path="algorithm.rs"]mod algorithm;
#[cfg(target_os="none")]#[panic_handler]fn panic(_: &core::panic::PanicInfo<'_>)->!{unsafe{core::arch::asm!("ud2",options(noreturn,nostack));}}
#[no_mangle]pub unsafe extern "C" fn nx_demo_grover(args:*const u32,n:u32,out:*mut i64)->i32{if args.is_null()||out.is_null()||n>67{return 1}match algorithm::grover(unsafe{core::slice::from_raw_parts(args,n as usize)}){Ok((v,k))=>{unsafe{core::ptr::copy_nonoverlapping(v.as_ptr(),out,k)}0},Err(e)=>e as i32}}

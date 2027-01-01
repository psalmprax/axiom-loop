#![cfg_attr(target_os="none", no_std)]
mod algorithm;
#[cfg(target_os="none")]
#[panic_handler]fn panic(_: &core::panic::PanicInfo<'_>)->!{loop{core::hint::spin_loop()}}
#[no_mangle]pub unsafe extern "C" fn nx_hhl_test(args:*const u32,len:usize,out:*mut i64)->u32{if args.is_null()||out.is_null()||len>16{return 1}match algorithm::hhl(unsafe{core::slice::from_raw_parts(args,len)}){Ok((v,n))=>{unsafe{core::ptr::copy_nonoverlapping(v.as_ptr(),out,n)};0},Err(e)=>e}}

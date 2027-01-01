#![cfg_attr(target_os="none",no_std)]
mod algorithm;
#[no_mangle]pub unsafe extern "C" fn nx_shor(args:*const u32,len:usize,out:*mut i64)->u32{
 if args.is_null()||out.is_null()||len!=3{return 1}
 match algorithm::shor(core::slice::from_raw_parts(args,len)){
  Ok((v,k))=>{core::ptr::copy_nonoverlapping(v.as_ptr(),out,k);0}
  Err(e)=>e
 }
}
#[no_mangle]pub unsafe extern "C" fn nx_shor_distribution(n:u32,a:u32,t:u32,out:*mut f64)->u32{
 if out.is_null(){return 1}
 if let Err(e)=algorithm::shor(&[n,a,t]){return e}
 let p=algorithm::qft(n,a,1usize<<t);
 core::ptr::copy_nonoverlapping(p.as_ptr(),out,1usize<<t);0
}
#[cfg(target_os="none")]
#[panic_handler]fn panic(_:&core::panic::PanicInfo)->!{loop{}}

mod algorithm;
mod baseline;
#[no_mangle]
pub unsafe extern "C" fn vqe_host(which:u32,args:*const u32,len:usize,out:*mut i64)->u32 {
    if args.is_null() || out.is_null() || len>35{return 1;}
    let a=core::slice::from_raw_parts(args,len);
    let r=if which==0{baseline::vqe(a)}else{algorithm::vqe_opt(a)};
    match r{Ok((r,n))=>{core::ptr::copy_nonoverlapping(r.as_ptr(),out,n);0},Err(e)=>e}
}

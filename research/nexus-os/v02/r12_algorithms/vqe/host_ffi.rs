mod algorithm;
#[no_mangle]
pub unsafe extern "C" fn vqe_host(args:*const u32,len:usize,out:*mut i64)->u32 {
    if args.is_null() || out.is_null() || len>35{return 1;}
    match algorithm::vqe(core::slice::from_raw_parts(args,len)){
        Ok((r,n))=>{core::ptr::copy_nonoverlapping(r.as_ptr(),out,n);0},Err(e)=>e
    }
}

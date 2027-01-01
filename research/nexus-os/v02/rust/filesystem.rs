//! NEXUS-QOS bounded persistent flat file service, independent banks at LBAs 3..36.
//! C callbacks identify the dedicated virtual data disk; returns are 1 on success.
//! Kernel ABI is single-service serialized. Public functions reject bad sizes,
//! but the trusted caller must provide valid, nonoverlapping memory ranges.
#![cfg_attr(all(target_os = "none", not(feature = "kernel_service")), no_std)]

use core::cell::UnsafeCell;
use core::sync::atomic::{AtomicBool, Ordering};

#[cfg(all(target_os = "none", not(feature = "kernel_service")))]
#[panic_handler]
fn panic(_: &core::panic::PanicInfo<'_>) -> ! {
    unsafe { core::arch::asm!("ud2", options(noreturn, nostack)); }
}

pub const FIRST_LBA: u32 = 3;
pub const LAST_LBA: u32 = 36;
pub const MAX_FILES: usize = 8;
pub const MAX_NAME: usize = 31;
pub const MAX_DATA: usize = 960;
const SECTOR: usize = 512;
const RECORD: usize = 1024;
const DATA_OFFSET: usize = 64;
const CONTENT: usize = MAX_FILES * RECORD;
const DATA_SECTORS: u32 = 16;
const BANK_SECTORS: u32 = 17;
const MAGIC: &[u8; 8] = b"NXFSv001";
const VERSION: u32 = 1;

pub const OK: i32 = 1;
pub const INVALID: i32 = -1;
pub const UNFORMATTED: i32 = -2;
pub const CORRUPT: i32 = -3;
pub const IO: i32 = -4;
pub const NOT_FOUND: i32 = -5;
pub const EXISTS: i32 = -6;
pub const FULL: i32 = -7;
pub const BUFFER: i32 = -8;
pub const NOT_MOUNTED: i32 = -9;
pub const BUSY: i32 = -10;
pub const GENERATION_EXHAUSTED: i32 = -11;

extern "C" {
    fn nx_fs_read_sector(lba: u32, sector: *mut u8) -> i32;
    fn nx_fs_write_sector(lba: u32, sector: *const u8) -> i32;
    fn nx_fs_flush() -> i32;
}

type Payload = [u8; CONTENT];
type Sector = [u8; SECTOR];

struct State {
    active: Payload,
    work: Payload,
    mounted: bool,
    bank: u32,
    seq: u64,
}
impl State {
    const fn new() -> Self {
        Self { active: [0; CONTENT], work: [0; CONTENT], mounted: false, bank: 0, seq: 0 }
    }
}

// One kernel service, deliberately not a per-process filesystem. The lock
// prevents concurrent or recursive callbacks entering while workspace is borrowed.
struct Service { lock: AtomicBool, state: UnsafeCell<State> }
unsafe impl Sync for Service {}
static SERVICE: Service = Service { lock: AtomicBool::new(false), state: UnsafeCell::new(State::new()) };
struct Unlock;
impl Drop for Unlock {
    fn drop(&mut self) { SERVICE.lock.store(false, Ordering::Release); }
}
fn service(f: impl FnOnce(&mut State) -> i32) -> i32 {
    if SERVICE.lock.compare_exchange(false, true, Ordering::Acquire, Ordering::Relaxed).is_err() {
        return BUSY;
    }
    let _unlock = Unlock;
    // The acquired lock gives the only mutable reference to static state.
    f(unsafe { &mut *SERVICE.state.get() })
}

const fn make_crc_table() -> [u32; 256] {
    let mut table = [0; 256]; let mut i = 0;
    while i < 256 {
        let mut c = i as u32; let mut k = 0;
        while k < 8 { c = if c & 1 != 0 { (c >> 1) ^ 0xedb88320 } else { c >> 1 }; k += 1; }
        table[i] = c; i += 1;
    }
    table
}
const CRC_TABLE: [u32; 256] = make_crc_table();
fn crc32(bytes: &[u8]) -> u32 {
    let mut c = !0u32;
    for &b in bytes { c = (c >> 8) ^ CRC_TABLE[((c ^ u32::from(b)) & 255) as usize]; }
    !c
}
fn get32(a: &[u8], i: usize) -> u32 { u32::from_le_bytes(a[i..i+4].try_into().unwrap()) }
fn get64(a: &[u8], i: usize) -> u64 { u64::from_le_bytes(a[i..i+8].try_into().unwrap()) }
fn put32(a: &mut [u8], i: usize, v: u32) { a[i..i+4].copy_from_slice(&v.to_le_bytes()); }
fn put64(a: &mut [u8], i: usize, v: u64) { a[i..i+8].copy_from_slice(&v.to_le_bytes()); }
fn name_valid(name: &[u8]) -> bool {
    !name.is_empty() && name.len() <= MAX_NAME && name != b"." && name != b".." &&
        name.iter().all(|b| b.is_ascii_alphanumeric() || matches!(*b, b'.' | b'_' | b'-'))
}
fn pathname(path: &[u8]) -> Option<&[u8]> {
    if path.first() == Some(&b'/') && name_valid(&path[1..]) { Some(&path[1..]) } else { None }
}
fn file_record(p: &Payload, i: usize) -> &[u8] { &p[i*RECORD..(i+1)*RECORD] }
fn file_record_mut(p: &mut Payload, i: usize) -> &mut [u8] { &mut p[i*RECORD..(i+1)*RECORD] }
fn name(r: &[u8]) -> &[u8] { &r[4..4+r[0] as usize] }
fn size(r: &[u8]) -> usize { u16::from_le_bytes([r[2],r[3]]) as usize }
fn count(p: &Payload) -> usize { (0..MAX_FILES).take_while(|&i| file_record(p,i)[0] != 0).count() }
fn lookup(p: &Payload, wanted: &[u8]) -> Option<usize> {
    (0..count(p)).find(|&i| name(file_record(p,i)) == wanted)
}
fn canonical_payload(p: &Payload) -> bool {
    let mut previous: Option<&[u8]> = None;
    let mut empty = false;
    for i in 0..MAX_FILES {
        let r = file_record(p,i); let n = r[0] as usize; let len = size(r);
        if n == 0 {
            if r.iter().any(|&v| v != 0) { return false; }
            empty = true; continue;
        }
        if empty || n > MAX_NAME || len > MAX_DATA || r[1] != 0 ||
            !name_valid(&r[4..4+n]) || r[4+n..DATA_OFFSET].iter().any(|&v| v != 0) ||
            r[DATA_OFFSET+len..].iter().any(|&v| v != 0) {
            return false;
        }
        let current = &r[4..4+n];
        if previous.is_some_and(|prev| prev >= current) { return false; }
        previous = Some(current);
    }
    true
}
fn fill_name(r: &mut [u8], n: &[u8]) {
    r[0] = n.len() as u8; r[4..DATA_OFFSET].fill(0);
    r[4..4+n.len()].copy_from_slice(n);
}
fn header(bank: u32, seq: u64, p: &Payload) -> Sector {
    let mut h = [0; SECTOR];
    h[..8].copy_from_slice(MAGIC); put32(&mut h,8,VERSION); put32(&mut h,12,bank);
    put64(&mut h,16,seq); put32(&mut h,24,CONTENT as u32); put32(&mut h,28,crc32(p));
    let crc = crc32(&h); put32(&mut h,32,crc); h
}
fn validate_header(mut h: Sector, bank: u32, p: &Payload) -> Option<u64> {
    let seq = get64(&h,16); let supplied_crc = get32(&h,32);
    if &h[..8] != MAGIC || get32(&h,8) != VERSION || get32(&h,12) != bank ||
        seq == 0 || ((seq-1)&1) != u64::from(bank) ||
        get32(&h,24) != CONTENT as u32 || get32(&h,28) != crc32(p) ||
        h[36..].iter().any(|&v| v != 0) || !canonical_payload(p) { return None; }
    h[32..36].fill(0);
    if crc32(&h) != supplied_crc { None } else { Some(seq) }
}
fn read_sector(lba:u32, dst:&mut [u8]) -> bool {
    (FIRST_LBA..=LAST_LBA).contains(&lba) && dst.len()==SECTOR &&
        unsafe { nx_fs_read_sector(lba,dst.as_mut_ptr()) == 1 }
}
fn write_sector(lba:u32, src:&[u8]) -> bool {
    (FIRST_LBA..=LAST_LBA).contains(&lba) && src.len()==SECTOR &&
        unsafe { nx_fs_write_sector(lba,src.as_ptr()) == 1 }
}
fn flush() -> bool { unsafe { nx_fs_flush() == 1 } }
enum Bank { Virgin, Valid(u64), Bad, Io }
fn load_bank(bank:u32, p:&mut Payload) -> Bank {
    let base = FIRST_LBA + BANK_SECTORS*bank;
    let mut h=[0;SECTOR];
    if !read_sector(base,&mut h) { return Bank::Io; }
    for i in 0..DATA_SECTORS as usize {
        if !read_sector(base+1+i as u32,&mut p[i*SECTOR..(i+1)*SECTOR]) { return Bank::Io; }
    }
    if h.iter().all(|&b| b==0) && p.iter().all(|&b| b==0) { return Bank::Virgin; }
    match validate_header(h,bank,p) { Some(seq)=>Bank::Valid(seq), None=>Bank::Bad }
}
fn mount(s:&mut State) -> i32 {
    s.mounted=false;
    let a=load_bank(0,&mut s.active); let b=load_bank(1,&mut s.work);
    let (bank,seq)=match (a,b) {
        (Bank::Io,_)|(_,Bank::Io)=>return IO,
        (Bank::Virgin,Bank::Virgin)=>return UNFORMATTED,
        (Bank::Valid(x),Bank::Valid(y)) if x>y=>(0,x),
        (Bank::Valid(x),Bank::Valid(y)) if y>x=>(1,y),
        (Bank::Valid(_),Bank::Valid(_))=>return CORRUPT,
        (Bank::Valid(x),_) =>(0,x),
        (_,Bank::Valid(y)) =>(1,y),
        _=>return CORRUPT,
    };
    if bank==1 { s.active.copy_from_slice(&s.work); }
    s.bank=bank;s.seq=seq;s.mounted=true;OK
}

// Data and header are written to the *inactive* bank only. Flush before
// publishing its header, then flush and read back every byte. A failed
// operation unmounts: the caller must remount because I/O may fail after commit.
fn persist(bank:u32,seq:u64,p:&Payload)->bool {
    assert!(canonical_payload(p));
    let base=FIRST_LBA+BANK_SECTORS*bank;
    let h=header(bank,seq,p);
    for i in 0..DATA_SECTORS as usize {
        if !write_sector(base+1+i as u32,&p[i*SECTOR..(i+1)*SECTOR]) {return false;}
    }
    if !flush() || !write_sector(base,&h) || !flush() {return false;}
    let mut check=[0;SECTOR];
    if !read_sector(base,&mut check) || check!=h {return false;}
    for i in 0..DATA_SECTORS as usize {
        if !read_sector(base+1+i as u32,&mut check) || check!=p[i*SECTOR..(i+1)*SECTOR] {return false;}
    }
    true
}
fn commit(s:&mut State)->i32 {
    if s.work == s.active { return OK; } // verified no-op elision
    let Some(seq)=s.seq.checked_add(1) else {return GENERATION_EXHAUSTED;};
    let bank=1-s.bank;
    if !persist(bank,seq,&s.work){s.mounted=false;return IO;}
    s.active.copy_from_slice(&s.work);s.seq=seq;s.bank=bank;OK
}
fn format(s:&mut State)->i32 {
    // No implicit destructive reset, even after corruption.
    match mount(s) {
        UNFORMATTED=>{
            s.work.fill(0);
            if !persist(0,1,&s.work){return IO;}
            s.active.fill(0);s.bank=0;s.seq=1;s.mounted=true;OK
        }
        IO=>IO,
        _=>CORRUPT,
    }
}
fn create(s:&mut State,n:&[u8])->i32 {
    if !s.mounted{return NOT_MOUNTED;}
    if lookup(&s.active,n).is_some(){return EXISTS;}
    let len=count(&s.active);
    if len==MAX_FILES{return FULL;}
    let i=(0..len).find(|&i| name(file_record(&s.active,i))>n).unwrap_or(len);
    s.work.copy_from_slice(&s.active);
    s.work.copy_within(i*RECORD..len*RECORD,(i+1)*RECORD);
    let r=file_record_mut(&mut s.work,i);r.fill(0);fill_name(r,n);
    commit(s)
}
fn write(s:&mut State,n:&[u8],data:&[u8])->i32 {
    if !s.mounted{return NOT_MOUNTED;}
    let Some(i)=lookup(&s.active,n) else{return NOT_FOUND;};
    s.work.copy_from_slice(&s.active);
    let r=file_record_mut(&mut s.work,i);r[2..4].copy_from_slice(&(data.len() as u16).to_le_bytes());
    r[DATA_OFFSET..].fill(0);r[DATA_OFFSET..DATA_OFFSET+data.len()].copy_from_slice(data);commit(s)
}
fn rename(s:&mut State,n:&[u8],new:&[u8])->i32 {
    if !s.mounted{return NOT_MOUNTED;}
    let Some(i)=lookup(&s.active,n)else{return NOT_FOUND;};
    if n==new{return OK;}
    if lookup(&s.active,new).is_some(){return EXISTS;}
    s.work.copy_from_slice(&s.active);fill_name(file_record_mut(&mut s.work,i),new);
    let len=count(&s.work);
    for k in 1..len {
        let mut j=k;
        while j>0 && name(file_record(&s.work,j-1))>name(file_record(&s.work,j)) {
            for z in 0..RECORD {s.work.swap((j-1)*RECORD+z,j*RECORD+z);}
            j-=1;
        }
    }
    commit(s)
}
fn delete(s:&mut State,n:&[u8])->i32 {
    if !s.mounted{return NOT_MOUNTED;}
    let Some(i)=lookup(&s.active,n)else{return NOT_FOUND;};
    let len=count(&s.active);
    s.work.copy_from_slice(&s.active);
    s.work.copy_within((i+1)*RECORD..len*RECORD,i*RECORD);
    file_record_mut(&mut s.work,len-1).fill(0);commit(s)
}

// All raw pointer entry points validate lengths/nulls before dereference.
unsafe fn cpath<'a>(p:*const u8,len:u32)->Option<&'a[u8]> {
    if p.is_null() || !(2..=MAX_NAME as u32+1).contains(&len){return None;}
    pathname(unsafe{core::slice::from_raw_parts(p,len as usize)})
}

#[no_mangle] pub extern "C" fn nxfs_mount()->i32 {service(mount)}
#[no_mangle] pub extern "C" fn nxfs_format()->i32 {service(format)}
#[no_mangle] pub unsafe extern "C" fn nxfs_create(p:*const u8,len:u32)->i32 {
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};service(|s|create(s,n))
}
#[no_mangle] pub unsafe extern "C" fn nxfs_write(p:*const u8,len:u32,data:*const u8,data_len:u32)->i32 {
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};
    if data_len>MAX_DATA as u32 || (data.is_null()&&data_len!=0){return INVALID;}
    let d=if data_len==0{&[][..]}else{unsafe{core::slice::from_raw_parts(data,data_len as usize)}};
    service(|s|write(s,n,d))
}
#[no_mangle] pub unsafe extern "C" fn nxfs_read(p:*const u8,len:u32,out:*mut u8,cap:u32)->i32 {
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};
    service(|s|{
        if !s.mounted{return NOT_MOUNTED;}
        let Some(i)=lookup(&s.active,n)else{return NOT_FOUND;};
        let r=file_record(&s.active,i);let len=size(r);
        if len>cap as usize{return BUFFER;}
        if len!=0 && out.is_null(){return INVALID;}
        if len!=0{unsafe{core::ptr::copy_nonoverlapping(r[DATA_OFFSET..].as_ptr(),out,len)};}
        len as i32
    })
}
#[no_mangle] pub unsafe extern "C" fn nxfs_list(index:u32,out:*mut u8,cap:u32)->i32 {
    service(|s|{
        if !s.mounted{return NOT_MOUNTED;}
        if index as usize>=count(&s.active){return NOT_FOUND;}
        let n=name(file_record(&s.active,index as usize));
        if n.len()+1>cap as usize{return BUFFER;}
        if out.is_null(){return INVALID;}
        unsafe{out.write(b'/');core::ptr::copy_nonoverlapping(n.as_ptr(),out.add(1),n.len());}
        (n.len()+1) as i32
    })
}
#[no_mangle] pub unsafe extern "C" fn nxfs_rename(p:*const u8,len:u32,new:*const u8,new_len:u32)->i32 {
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};
    let Some(nn)=(unsafe{cpath(new,new_len)})else{return INVALID;};
    service(|s|rename(s,n,nn))
}
#[no_mangle] pub unsafe extern "C" fn nxfs_delete(p:*const u8,len:u32)->i32 {
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};service(|s|delete(s,n))
}

// User-facing additive file services. They share the original journal and
// lock, and neither change NXFSv001 nor expose the optimizer checkpoint.
pub const USER_CAPACITY: usize = 7;
pub const STAT_LEN: usize = 56;
pub const EXPORT_MAX: usize = 64 + MAX_FILES * (40 + MAX_NAME + 1 + MAX_DATA);
pub const STALE: i32 = -12;
pub const RESERVED: i32 = -13;
const RESERVED_NAME: &[u8] = b".nexus-opt";
const EXPORT_MAGIC: &[u8;8] = b"NXUSER01";

fn user_reserved(n:&[u8])->bool { n == RESERVED_NAME }
fn user_count(p:&Payload)->usize {
    (0..count(p)).filter(|&i| !user_reserved(name(file_record(p,i)))).count()
}

// FIPS 180-4 SHA-256, bounded no_std implementation, for portable content
// identity. This is not a signature or authorization mechanism.
const SHA_K:[u32;64]=[
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2,
];
fn sha_block(h:&mut[u32;8],block:&[u8]){
    let mut w=[0u32;64];
    for i in 0..16 { w[i]=u32::from_be_bytes(block[i*4..i*4+4].try_into().unwrap()); }
    for i in 16..64 {
        let a=w[i-15];let b=w[i-2];
        let s0=a.rotate_right(7)^a.rotate_right(18)^(a>>3);
        let s1=b.rotate_right(17)^b.rotate_right(19)^(b>>10);
        w[i]=w[i-16].wrapping_add(s0).wrapping_add(w[i-7]).wrapping_add(s1);
    }
    let(mut a,mut b,mut c,mut d,mut e,mut f,mut g,mut hh)=(h[0],h[1],h[2],h[3],h[4],h[5],h[6],h[7]);
    for i in 0..64 {
        let s1=e.rotate_right(6)^e.rotate_right(11)^e.rotate_right(25);
        let ch=(e&f)^(!e&g);
        let t1=hh.wrapping_add(s1).wrapping_add(ch).wrapping_add(SHA_K[i]).wrapping_add(w[i]);
        let s0=a.rotate_right(2)^a.rotate_right(13)^a.rotate_right(22);
        let maj=(a&b)^(a&c)^(b&c);
        let t2=s0.wrapping_add(maj);
        hh=g;g=f;f=e;e=d.wrapping_add(t1);d=c;c=b;b=a;a=t1.wrapping_add(t2);
    }
    for (x,y) in h.iter_mut().zip([a,b,c,d,e,f,g,hh]) {*x=x.wrapping_add(y);}
}
fn sha256(data:&[u8])->[u8;32] {
    let mut h=[0x6a09e667u32,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
    let mut chunks=data.chunks_exact(64);
    for block in &mut chunks {sha_block(&mut h,block);}
    let rem=chunks.remainder();let mut tail=[0u8;128];tail[..rem.len()].copy_from_slice(rem);tail[rem.len()]=0x80;
    let used=if rem.len()<56 {64}else{128};
    tail[used-8..used].copy_from_slice(&((data.len() as u64)*8).to_be_bytes());
    for block in tail[..used].chunks_exact(64){sha_block(&mut h,block);}
    let mut out=[0u8;32];for (i,x) in h.iter().enumerate(){out[i*4..i*4+4].copy_from_slice(&x.to_be_bytes());}out
}

fn insert_user_record(s:&mut State,n:&[u8],data:&[u8])->i32{
    if user_reserved(n){return RESERVED;}
    if !s.mounted{return NOT_MOUNTED;}
    if lookup(&s.active,n).is_some(){return EXISTS;}
    let len=count(&s.active);
    if len==MAX_FILES||user_count(&s.active)>=USER_CAPACITY{return FULL;}
    let i=(0..len).find(|&j|name(file_record(&s.active,j))>n).unwrap_or(len);
    s.work.copy_from_slice(&s.active);
    s.work.copy_within(i*RECORD..len*RECORD,(i+1)*RECORD);
    let r=file_record_mut(&mut s.work,i);
    r.fill(0);fill_name(r,n);r[2..4].copy_from_slice(&(data.len() as u16).to_le_bytes());
    r[DATA_OFFSET..DATA_OFFSET+data.len()].copy_from_slice(data);
    commit(s)
}
fn copy_user(s:&mut State,n:&[u8],new:&[u8],guard:Option<(u64,&[u8])>)->i32{
    if user_reserved(n)||user_reserved(new){return RESERVED;}
    if !s.mounted{return NOT_MOUNTED;}
    let Some(i)=lookup(&s.active,n)else{return NOT_FOUND;};
    if lookup(&s.active,new).is_some(){return EXISTS;}
    let r=file_record(&s.active,i);let len=size(r);
    let data=&r[DATA_OFFSET..DATA_OFFSET+len];
    if let Some((seq,digest))=guard {
        if seq!=s.seq||digest!=sha256(data){return STALE;}
    }
    let mut local=[0u8;MAX_DATA];local[..len].copy_from_slice(data);
    insert_user_record(s,new,&local[..len])
}

#[no_mangle] pub unsafe extern "C" fn nxfs_user_create_data(p:*const u8,len:u32,data:*const u8,data_len:u32)->i32{
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};
    if data_len>MAX_DATA as u32||(data.is_null()&&data_len!=0){return INVALID;}
    let bytes=if data_len==0{&[][..]}else{unsafe{core::slice::from_raw_parts(data,data_len as usize)}};
    service(|s|insert_user_record(s,n,bytes))
}
#[no_mangle] pub unsafe extern "C" fn nxfs_user_copy(p:*const u8,len:u32,new:*const u8,new_len:u32)->i32{
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};
    let Some(nn)=(unsafe{cpath(new,new_len)})else{return INVALID;};
    service(|s|copy_user(s,n,nn,None))
}
#[no_mangle] pub unsafe extern "C" fn nxfs_user_copy_if(p:*const u8,len:u32,new:*const u8,new_len:u32,expected_generation:u64,expected_sha:*const u8,expected_sha_len:u32)->i32{
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};
    let Some(nn)=(unsafe{cpath(new,new_len)})else{return INVALID;};
    if expected_generation==0||expected_sha_len!=32||expected_sha.is_null(){return INVALID;}
    let sha=unsafe{core::slice::from_raw_parts(expected_sha,32)};
    service(|s|copy_user(s,n,nn,Some((expected_generation,sha))))
}
#[no_mangle] pub unsafe extern "C" fn nxfs_user_stat(p:*const u8,len:u32,out:*mut u8,cap:u32)->i32{
    let Some(n)=(unsafe{cpath(p,len)})else{return INVALID;};
    service(|s|{
        if user_reserved(n){return RESERVED;}
        if !s.mounted{return NOT_MOUNTED;}
        let Some(i)=lookup(&s.active,n)else{return NOT_FOUND;};
        if cap<STAT_LEN as u32{return BUFFER;}if out.is_null(){return INVALID;}
        let r=file_record(&s.active,i);let len=size(r);let data=&r[DATA_OFFSET..DATA_OFFSET+len];
        let mut b=[0u8;STAT_LEN];
        put32(&mut b,0,1);put32(&mut b,4,len as u32);put64(&mut b,8,s.seq);
        put32(&mut b,16,crc32(data));b[24..56].copy_from_slice(&sha256(data));
        unsafe{core::ptr::copy_nonoverlapping(b.as_ptr(),out,STAT_LEN);}
        STAT_LEN as i32
    })
}
#[no_mangle] pub unsafe extern "C" fn nxfs_user_export(out:*mut u8,cap:u32)->i32{
    service(|s|{
        if !s.mounted{return NOT_MOUNTED;}
        // Calculate entire required capacity before writing a single byte.
        // Legacy volumes with eight nonreserved files can still be exported.
        let mut need=64usize;
        for i in 0..count(&s.active){
            let r=file_record(&s.active,i);if !user_reserved(name(r)){need+=40+name(r).len()+1+size(r);}
        }
        if need>cap as usize{return BUFFER;}if out.is_null(){return INVALID;}
        let b=unsafe{core::slice::from_raw_parts_mut(out,need)};
        b[..64].fill(0);let mut at=64;
        for i in 0..count(&s.active){
            let r=file_record(&s.active,i);let n=name(r);if user_reserved(n){continue;}
            let len=size(r);let data=&r[DATA_OFFSET..DATA_OFFSET+len];let path_len=n.len()+1;
            b[at..at+2].copy_from_slice(&(path_len as u16).to_le_bytes());
            b[at+2..at+4].copy_from_slice(&(len as u16).to_le_bytes());
            put32(b,at+4,crc32(data));b[at+8..at+40].copy_from_slice(&sha256(data));at+=40;
            b[at]=b'/';b[at+1..at+path_len].copy_from_slice(n);at+=path_len;
            b[at..at+len].copy_from_slice(data);at+=len;
        }
        debug_assert_eq!(at,need);
        let digest=sha256(&b[64..]);
        b[..8].copy_from_slice(EXPORT_MAGIC);put32(b,8,1);put32(b,12,user_count(&s.active) as u32);
        put64(b,16,s.seq);put32(b,24,(need-64) as u32);b[32..64].copy_from_slice(&digest);
        need as i32
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    fn bitwise_crc(bytes: &[u8])->u32 {
        let mut c = !0u32;
        for &b in bytes {
            c ^= u32::from(b);
            for _ in 0..8 {c=if c&1!=0{(c>>1)^0xedb88320}else{c>>1};}
        }
        !c
    }
    #[test]
    fn crc_exact_regenerations_and_timing() {
        assert_eq!(crc32(b"123456789"),0xcbf43926);
        let mut state=0x9e3779b97f4a7c15u64;let mut data=[0u8;CONTENT];
        for i in 0..512 {
            for b in &mut data {state^=state<<13;state^=state>>7;state^=state<<17;*b=state as u8;}
            let n=(state as usize)%(CONTENT+1);
            assert_eq!(crc32(&data[..n]),bitwise_crc(&data[..n]),"{i}");
        }
        // Timing is evidence, not an architecture-independent performance test.
        let (mut a,mut b)=(0u32,0u32); let start=std::time::Instant::now();
        for i in 0..512 {data[0]=i as u8;a^=std::hint::black_box(bitwise_crc(std::hint::black_box(&data)));}
        let reference=start.elapsed();let start=std::time::Instant::now();
        for i in 0..512 {data[0]=i as u8;b^=std::hint::black_box(crc32(std::hint::black_box(&data)));}
        let candidate=start.elapsed();assert_eq!(a,b);
        println!("CRC32 bitwise {}ns, table {}ns, checksum {a:08x}, 512 independent random prefixes verified",
                 reference.as_nanos(),candidate.as_nanos());
    }
    #[test]
    fn raw_path_and_record_contract() {
        assert!(pathname(b"/a._-").is_some());assert!(pathname(b"/.a").is_some());
        assert!(pathname(b"/").is_none());assert!(pathname(b"/..").is_none());
        assert!(pathname(b"/a\0").is_none());
        let mut p=[0u8;CONTENT];assert!(canonical_payload(&p));
        fill_name(file_record_mut(&mut p,0),b"b");
        fill_name(file_record_mut(&mut p,1),b"a");
        assert!(!canonical_payload(&p));
        p.fill(0);fill_name(file_record_mut(&mut p,1),b"a");
        assert!(!canonical_payload(&p)); // noncontiguous entries
        p.fill(0);fill_name(file_record_mut(&mut p,0),b"a");
        let h=header(0,1,&p);assert_eq!(validate_header(h,0,&p),Some(1));
        assert_eq!(validate_header(h,1,&p),None);
    }
}

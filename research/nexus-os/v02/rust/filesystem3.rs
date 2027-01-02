//! NXFSv003 independent extent volume. Metadata copy-on-write and per-slot data banks.
#![cfg_attr(all(target_os="none",not(feature="kernel_service")),no_std)]
use core::{cell::UnsafeCell,sync::atomic::{AtomicBool,Ordering}};
#[cfg(all(target_os="none",not(feature="kernel_service")))]
#[panic_handler] fn panic(_: &core::panic::PanicInfo<'_>)->!{unsafe{core::arch::asm!("ud2",options(noreturn,nostack));}}
pub const FIRST_LBA:u32=1024;
pub const LAST_LBA:u32=33857;
pub const MAX_ENTRIES:usize=128;
pub const MAX_PATH:usize=80;
pub const MAX_FILE:usize=65536;
pub const CHUNK:usize=4096;
const RECORD:usize=128;
const CONTENT:usize=MAX_ENTRIES*RECORD;
const EXTENT_SECTORS:u32=128;
const META_SECTORS:u32=33;
const SECTOR:usize=512;
const DATA_LBA:u32=FIRST_LBA+2*META_SECTORS;
const MAGIC:&[u8;8]=b"NXFSv003";
type Payload=[u8;CONTENT];
pub const OK:i32=1;
pub const INVALID:i32=-1;
pub const UNFORMATTED:i32=-2;
pub const CORRUPT:i32=-3;
pub const IO:i32=-4;
pub const NOT_FOUND:i32=-5;
pub const EXISTS:i32=-6;
pub const FULL:i32=-7;
pub const BUFFER:i32=-8;
pub const NOT_MOUNTED:i32=-9;
pub const BUSY:i32=-10;
pub const EXHAUSTED:i32=-11;
pub const STALE:i32=-12;
pub const RESERVED:i32=-13;
pub const NOT_DIR:i32=-14;
pub const IS_DIR:i32=-15;
pub const NOT_EMPTY:i32=-16;
pub const INCOMPLETE:i32=-17;
pub const DUPLICATE:i32=-18;
extern "C"{fn nx_fs3_read_sector(lba:u32,out:*mut u8)->i32;fn nx_fs3_write_sector(lba:u32,data:*const u8)->i32;fn nx_fs3_flush()->i32;}
struct Stage{token:u64,generation:u64,path:[u8;MAX_PATH],plen:usize,size:usize,replace:bool,covered:usize}
impl Stage{const fn new()->Self{Self{token:0,generation:0,path:[0;MAX_PATH],plen:0,size:0,replace:false,covered:0}}}
struct State{active:Payload,work:Payload,io:[u8;MAX_FILE],stage_data:[u8;MAX_FILE],coverage:[u8;MAX_FILE/8],stage:Stage,last_token:u64,seq:u64,bank:u32,mounted:bool}
impl State{const fn new()->Self{Self{active:[0;CONTENT],work:[0;CONTENT],io:[0;MAX_FILE],stage_data:[0;MAX_FILE],coverage:[0;MAX_FILE/8],stage:Stage::new(),last_token:0,seq:0,bank:0,mounted:false}}}
struct Service{lock:AtomicBool,state:UnsafeCell<State>}
unsafe impl Sync for Service{}
static SERVICE:Service=Service{lock:AtomicBool::new(false),state:UnsafeCell::new(State::new())};
struct Unlock;impl Drop for Unlock{fn drop(&mut self){SERVICE.lock.store(false,Ordering::Release);}}
fn service(f:impl FnOnce(&mut State)->i32)->i32{if SERVICE.lock.compare_exchange(false,true,Ordering::Acquire,Ordering::Relaxed).is_err(){return BUSY;}let _u=Unlock;f(unsafe{&mut*SERVICE.state.get()})}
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


fn name_valid(n:&[u8])->bool{!n.is_empty()&&n!=b"."&&n!=b".."&&n.iter().all(|x|x.is_ascii_alphanumeric()||matches!(*x,b'.'|b'_'|b'-'))}
fn pathname(p:&[u8])->bool{p==b"/"||p.len()<=MAX_PATH&&p.first()==Some(&b'/')&&p[1..].split(|&x|x==b'/').all(name_valid)}
fn reserved(n:&[u8])->bool{n.split(|&x|x==b'/').any(|x|x==b".nexus-opt")}
fn parent(p:&[u8])->&[u8]{let i=p.iter().rposition(|&x|x==b'/').unwrap();if i==0{b"/"}else{&p[..i]}}
fn descendant(p:&[u8],d:&[u8])->bool{p.len()>d.len()&&p.starts_with(d)&&p[d.len()]==b'/'}
fn rec(p:&Payload,i:usize)->&[u8]{&p[i*RECORD..(i+1)*RECORD]}
fn rec_mut(p:&mut Payload,i:usize)->&mut[u8]{&mut p[i*RECORD..(i+1)*RECORD]}
fn name(r:&[u8])->&[u8]{&r[16..16+r[0] as usize]}
fn directory(r:&[u8])->bool{r[1]==1}
fn size(r:&[u8])->usize{get32(r,4) as usize}
fn lookup(p:&Payload,n:&[u8])->Option<usize>{(0..MAX_ENTRIES).find(|&i|{let r=rec(p,i);r[0]!=0&&name(r)==n})}
fn free(p:&Payload)->Option<usize>{(0..MAX_ENTRIES).find(|&i|rec(p,i)[0]==0)}
fn dir_exists(p:&Payload,n:&[u8])->Result<(),i32>{if n==b"/"{return Ok(());}let Some(i)=lookup(p,n)else{return Err(NOT_FOUND);};if directory(rec(p,i)){Ok(())}else{Err(NOT_DIR)}}
fn set_name(r:&mut[u8],n:&[u8]){r[0]=n.len() as u8;r[16..96].fill(0);r[16..16+n.len()].copy_from_slice(n);}
fn canonical(p:&Payload)->bool{
 for i in 0..MAX_ENTRIES{
  let r=rec(p,i);let n=r[0] as usize;if n==0{if r.iter().any(|&v|v!=0){return false;}continue;}
  if n>MAX_PATH||r[1]>1||r[2]>1||r[3]!=0||size(r)>MAX_FILE||r[12..16].iter().any(|&x|x!=0)||r[16+n..96].iter().any(|&x|x!=0){return false;}
  let x=name(r);if !pathname(x)||reserved(x)||x==b"/"{return false;}
  if directory(r)&&(r[2]!=0||size(r)!=0||get32(r,8)!=0||r[96..128]!=sha256(&[])){return false;}
 }
 // Names now checked before any lookup can index malformed length.
 for i in 0..MAX_ENTRIES{let r=rec(p,i);if r[0]==0{continue;}
  if lookup(p,name(r))!=Some(i)||dir_exists(p,parent(name(r))).is_err(){return false;}
 }
 true
}
fn read_sector(lba:u32,b:&mut[u8])->bool{(FIRST_LBA..=LAST_LBA).contains(&lba)&&b.len()==SECTOR&&unsafe{nx_fs3_read_sector(lba,b.as_mut_ptr())==1}}
fn write_sector(lba:u32,b:&[u8])->bool{(FIRST_LBA..=LAST_LBA).contains(&lba)&&b.len()==SECTOR&&unsafe{nx_fs3_write_sector(lba,b.as_ptr())==1}}
fn flush()->bool{unsafe{nx_fs3_flush()==1}}
fn data_lba(i:usize,b:u8)->u32{DATA_LBA+(i as u32*2+u32::from(b))*EXTENT_SECTORS}
fn header(bank:u32,seq:u64,p:&Payload)->[u8;SECTOR]{let mut h=[0;SECTOR];h[..8].copy_from_slice(MAGIC);put32(&mut h,8,3);put32(&mut h,12,bank);put64(&mut h,16,seq);put32(&mut h,24,CONTENT as u32);put32(&mut h,28,crc32(p));let c=crc32(&h);put32(&mut h,32,c);h}
enum Bank{Virgin,Valid(u64),Bad,Io}
fn read_extent(i:usize,r:&[u8],buf:&mut[u8;MAX_FILE])->Result<(),i32>{
 let n=size(r);let base=data_lba(i,r[2]);let sectors=(n+SECTOR-1)/SECTOR;
 for j in 0..sectors{if !read_sector(base+j as u32,&mut buf[j*SECTOR..(j+1)*SECTOR]){return Err(IO);}}
 if buf[n..sectors*SECTOR].iter().any(|&x|x!=0)||get32(r,8)!=crc32(&buf[..n])||r[96..128]!=sha256(&buf[..n]){return Err(CORRUPT);}
 Ok(())
}
fn load_bank(bank:u32,p:&mut Payload,io:&mut[u8;MAX_FILE])->Bank{
 let base=FIRST_LBA+META_SECTORS*bank;let mut h=[0;SECTOR];if !read_sector(base,&mut h){return Bank::Io;}
 for j in 0..CONTENT/SECTOR{if !read_sector(base+1+j as u32,&mut p[j*SECTOR..(j+1)*SECTOR]){return Bank::Io;}}
 if h.iter().all(|&b|b==0)&&p.iter().all(|&b|b==0){return Bank::Virgin;}
 let seq=get64(&h,16);if h!=header(bank,seq,p)||seq==0||((seq-1)&1)!=u64::from(bank)||!canonical(p){return Bank::Bad;}
 for i in 0..MAX_ENTRIES{let r=rec(p,i);if r[0]!=0&&!directory(r){match read_extent(i,r,io){Ok(())=>{},Err(IO)=>return Bank::Io,_=>return Bank::Bad}}}
 Bank::Valid(seq)
}
fn clear_stage(s:&mut State){s.stage=Stage::new();s.stage_data.fill(0);s.coverage.fill(0);}
fn mount(s:&mut State)->i32{
 clear_stage(s);s.mounted=false;
 let a=load_bank(0,&mut s.active,&mut s.io);let b=load_bank(1,&mut s.work,&mut s.io);
 let (bank,seq)=match(a,b){(Bank::Io,_)|(_,Bank::Io)=>return IO,(Bank::Virgin,Bank::Virgin)=>return UNFORMATTED,(Bank::Valid(x),Bank::Valid(y)) if x>y=>(0,x),(Bank::Valid(x),Bank::Valid(y)) if y>x=>(1,y),(Bank::Valid(_),Bank::Valid(_))=>return CORRUPT,(Bank::Valid(x),_)=>(0,x),(_,Bank::Valid(y))=>(1,y),_=>return CORRUPT};
 if bank==1{s.active.copy_from_slice(&s.work);}s.seq=seq;s.bank=bank;s.mounted=true;OK
}
fn persist_meta(bank:u32,seq:u64,p:&Payload)->bool{
 let base=FIRST_LBA+META_SECTORS*bank;let h=header(bank,seq,p);
 for j in 0..CONTENT/SECTOR{if !write_sector(base+1+j as u32,&p[j*SECTOR..(j+1)*SECTOR]){return false;}}
 if !flush()||!write_sector(base,&h)||!flush(){return false;}
 let mut b=[0;SECTOR];if !read_sector(base,&mut b)||b!=h{return false;}
 for j in 0..CONTENT/SECTOR{if !read_sector(base+1+j as u32,&mut b)||b!=p[j*SECTOR..(j+1)*SECTOR]{return false;}}
 true
}
fn commit(s:&mut State)->i32{
 if !canonical(&s.work){return CORRUPT;}
 if s.work==s.active{return OK;}
 let Some(g)=s.seq.checked_add(1)else{return EXHAUSTED;};let b=1-s.bank;
 if !persist_meta(b,g,&s.work){s.mounted=false;return IO;}s.active.copy_from_slice(&s.work);s.seq=g;s.bank=b;OK
}
fn format(s:&mut State)->i32{
 match mount(s){UNFORMATTED=>{},IO=>return IO,_=>return CORRUPT}
 // Never infer that zeroed metadata means a virgin volume if data still exists.
 let mut b=[0;SECTOR];for lba in DATA_LBA..=LAST_LBA{if !read_sector(lba,&mut b){return IO;}if b.iter().any(|&x|x!=0){return CORRUPT;}}
 s.work.fill(0);if !persist_meta(0,1,&s.work){return IO;}s.active.fill(0);s.seq=1;s.bank=0;s.mounted=true;OK
}
fn write_extent(i:usize,bank:u8,data:&[u8])->bool{
 let base=data_lba(i,bank);let mut b=[0;SECTOR];let mut r=[0;SECTOR];
 for (j,chunk) in data.chunks(SECTOR).enumerate(){b.fill(0);b[..chunk.len()].copy_from_slice(chunk);if !write_sector(base+j as u32,&b){return false;}}
 if !flush(){return false;}
 for(j,chunk)in data.chunks(SECTOR).enumerate(){if !read_sector(base+j as u32,&mut r)||&r[..chunk.len()]!=chunk||r[chunk.len()..].iter().any(|&x|x!=0){return false;}}
 true
}
fn mkdir(s:&mut State,n:&[u8])->i32{
 if reserved(n){return RESERVED;}if !s.mounted{return NOT_MOUNTED;}if n==b"/"||lookup(&s.active,n).is_some(){return EXISTS;}
 if let Err(e)=dir_exists(&s.active,parent(n)){return e;}let Some(i)=free(&s.active)else{return FULL;};
 s.work.copy_from_slice(&s.active);let r=rec_mut(&mut s.work,i);set_name(r,n);r[1]=1;r[96..128].copy_from_slice(&sha256(&[]));commit(s)
}
fn remove(s:&mut State,n:&[u8])->i32{
 if reserved(n)||n==b"/"{return RESERVED;}if !s.mounted{return NOT_MOUNTED;}let Some(i)=lookup(&s.active,n)else{return NOT_FOUND;};
 if directory(rec(&s.active,i))&&(0..MAX_ENTRIES).any(|j|{let r=rec(&s.active,j);r[0]!=0&&descendant(name(r),n)}){return NOT_EMPTY;}
 s.work.copy_from_slice(&s.active);rec_mut(&mut s.work,i).fill(0);commit(s)
}
fn move_tree(s:&mut State,from:&[u8],to:&[u8])->i32{
 if reserved(from)||reserved(to)||from==b"/"||to==b"/"{return RESERVED;}if !s.mounted{return NOT_MOUNTED;}
 if lookup(&s.active,from).is_none(){return NOT_FOUND;}if from==to{return OK;}if lookup(&s.active,to).is_some(){return EXISTS;}
 if descendant(to,from){return INVALID;}if let Err(e)=dir_exists(&s.active,parent(to)){return e;}
 s.work.copy_from_slice(&s.active);
 for i in 0..MAX_ENTRIES{let r=rec(&s.active,i);if r[0]==0{continue;}let old=name(r);
  if old==from||descendant(old,from){let tail=&old[from.len()..];let mut b=[0;MAX_PATH];let n=to.len()+tail.len();if n>MAX_PATH{return INVALID;}b[..to.len()].copy_from_slice(to);b[to.len()..n].copy_from_slice(tail);set_name(rec_mut(&mut s.work,i),&b[..n]);}
 }
 if !canonical(&s.work){return INVALID;}commit(s)
}
fn preflight(s:&State,n:&[u8],replace:bool,g:u64)->Result<usize,i32>{
 if reserved(n){return Err(RESERVED);}if !s.mounted{return Err(NOT_MOUNTED);}if g==0||g!=s.seq{return Err(STALE);}
 if n==b"/"{return Err(IS_DIR);}
 match (lookup(&s.active,n),replace){
  (Some(i),true)=>if directory(rec(&s.active,i)){Err(IS_DIR)}else{Ok(i)},
  (Some(_),false)=>Err(EXISTS),(None,true)=>Err(NOT_FOUND),
  (None,false)=>{dir_exists(&s.active,parent(n))?;free(&s.active).ok_or(FULL)}
 }
}
fn begin(s:&mut State,n:&[u8],size:usize,replace:bool,g:u64)->Result<u64,i32>{
 if s.stage.token!=0{return Err(BUSY);}preflight(s,n,replace,g)?;
 let Some(t)=s.last_token.checked_add(1)else{return Err(EXHAUSTED);};s.last_token=t;
 s.stage=Stage::new();s.stage.token=t;s.stage.generation=g;s.stage.path[..n.len()].copy_from_slice(n);s.stage.plen=n.len();s.stage.size=size;s.stage.replace=replace;
 s.coverage.fill(0);s.stage_data.fill(0);Ok(t)
}
fn stage_write(s:&mut State,t:u64,offset:usize,d:&[u8])->i32{
 if t==0||t!=s.stage.token{return STALE;}if !s.mounted{return NOT_MOUNTED;}if s.stage.generation!=s.seq{return STALE;}
 let Some(end)=offset.checked_add(d.len())else{return INVALID;};if d.is_empty()||end>s.stage.size{return INVALID;}
 if(offset..end).any(|i|s.coverage[i/8]&(1<<(i%8))!=0){return DUPLICATE;}
 s.stage_data[offset..end].copy_from_slice(d);for i in offset..end{s.coverage[i/8]|=1<<(i%8);}s.stage.covered+=d.len();OK
}
fn publish(s:&mut State,t:u64)->i32{
 if t==0||t!=s.stage.token{return STALE;}if !s.mounted{return NOT_MOUNTED;}if s.stage.generation!=s.seq{return STALE;}
 if s.stage.covered!=s.stage.size{return INCOMPLETE;}
 let n=&s.stage.path[..s.stage.plen];let i=match preflight(s,n,s.stage.replace,s.stage.generation){Ok(i)=>i,Err(e)=>return e};
 if s.seq==u64::MAX{return EXHAUSTED;}
 let bank=if s.stage.replace{1-rec(&s.active,i)[2]}else{0};let d=&s.stage_data[..s.stage.size];
 if !write_extent(i,bank,d){s.mounted=false;clear_stage(s);return IO;}
 s.work.copy_from_slice(&s.active);let r=rec_mut(&mut s.work,i);r.fill(0);set_name(r,n);r[2]=bank;put32(r,4,d.len() as u32);put32(r,8,crc32(d));r[96..128].copy_from_slice(&sha256(d));
 let result=commit(s);clear_stage(s);result
}
unsafe fn cpath<'a>(p:*const u8,len:u32)->Option<&'a[u8]>{if p.is_null()||!(1..=MAX_PATH as u32).contains(&len){return None;}let n=unsafe{core::slice::from_raw_parts(p,len as usize)};if pathname(n){Some(n)}else{None}}
unsafe fn cdata<'a>(p:*const u8,len:u32)->Option<&'a[u8]>{if len>CHUNK as u32||(len!=0&&p.is_null()){return None;}Some(if len==0{&[][..]}else{unsafe{core::slice::from_raw_parts(p,len as usize)}})}
#[no_mangle]pub extern "C" fn nxfs3_mount()->i32{service(mount)}
#[no_mangle]pub extern "C" fn nxfs3_format()->i32{service(format)}
#[no_mangle]pub unsafe extern "C" fn nxfs3_mkdir(p:*const u8,l:u32)->i32{let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};service(|s|mkdir(s,n))}
#[no_mangle]pub unsafe extern "C" fn nxfs3_delete(p:*const u8,l:u32)->i32{let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};service(|s|remove(s,n))}
#[no_mangle]pub unsafe extern "C" fn nxfs3_rename(p:*const u8,l:u32,to:*const u8,tl:u32)->i32{let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};let Some(t)=(unsafe{cpath(to,tl)})else{return INVALID;};service(|s|move_tree(s,n,t))}
#[no_mangle]pub unsafe extern "C" fn nxfs3_stage_begin(p:*const u8,l:u32,size:u32,replace:u32,g:u64,token:*mut u64)->i32{
 let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};if size>MAX_FILE as u32||replace>1||token.is_null(){return INVALID;}
 service(|s|match begin(s,n,size as usize,replace==1,g){Ok(t)=>{unsafe{token.write_unaligned(t)};OK},Err(e)=>e})
}
#[no_mangle]pub unsafe extern "C" fn nxfs3_stage_write(t:u64,offset:u32,p:*const u8,l:u32)->i32{let Some(d)=(unsafe{cdata(p,l)})else{return INVALID;};service(|s|stage_write(s,t,offset as usize,d))}
#[no_mangle]pub extern "C" fn nxfs3_stage_commit(t:u64)->i32{service(|s|publish(s,t))}
#[no_mangle]pub extern "C" fn nxfs3_stage_abort(t:u64)->i32{service(|s|{if t==0||t!=s.stage.token{return STALE;}clear_stage(s);OK})}
fn direct(s:&mut State,n:&[u8],d:&[u8],replace:bool,g:u64)->i32{
 let t=match begin(s,n,d.len(),replace,g){Ok(t)=>t,Err(e)=>return e};
 if !d.is_empty(){let r=stage_write(s,t,0,d);if r!=OK{clear_stage(s);return r;}}let r=publish(s,t);if r!=OK{clear_stage(s);}r
}
#[no_mangle]pub unsafe extern "C" fn nxfs3_create_data(p:*const u8,l:u32,d:*const u8,dl:u32)->i32{let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};let Some(b)=(unsafe{cdata(d,dl)})else{return INVALID;};service(|s|direct(s,n,b,false,s.seq))}
#[no_mangle]pub unsafe extern "C" fn nxfs3_write_data(p:*const u8,l:u32,d:*const u8,dl:u32,g:u64)->i32{let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};let Some(b)=(unsafe{cdata(d,dl)})else{return INVALID;};service(|s|direct(s,n,b,true,g))}
#[no_mangle]pub unsafe extern "C" fn nxfs3_read_chunk(p:*const u8,l:u32,offset:u32,out:*mut u8,cap:u32,g:u64)->i32{
 let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};if cap>CHUNK as u32{return INVALID;}service(|s|{
 if reserved(n){return RESERVED;}if !s.mounted{return NOT_MOUNTED;}if g!=0&&g!=s.seq{return STALE;}if n==b"/"{return IS_DIR;}
 let Some(i)=lookup(&s.active,n)else{return NOT_FOUND;};let r=rec(&s.active,i);if directory(r){return IS_DIR;}
 let len=size(r);if offset as usize>len{return INVALID;}let n=(len-offset as usize).min(cap as usize);
 if n!=0&&out.is_null(){return INVALID;}if let Err(e)=read_extent(i,r,&mut s.io){s.mounted=false;return e;}
 if n!=0{unsafe{core::ptr::copy_nonoverlapping(s.io[offset as usize..].as_ptr(),out,n)}};n as i32
 })
}
#[no_mangle]pub unsafe extern "C" fn nxfs3_stat(p:*const u8,l:u32,out:*mut u8,cap:u32)->i32{
 let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};service(|s|{
 if reserved(n){return RESERVED;}if !s.mounted{return NOT_MOUNTED;}let mut b=[0;56];put32(&mut b,0,1);put64(&mut b,8,s.seq);
 if n==b"/"{put32(&mut b,20,1);b[24..56].copy_from_slice(&sha256(&[]));}else{
 let Some(i)=lookup(&s.active,n)else{return NOT_FOUND;};let r=rec(&s.active,i);put32(&mut b,4,size(r) as u32);put32(&mut b,16,get32(r,8));put32(&mut b,20,u32::from(directory(r)));b[24..56].copy_from_slice(&r[96..128]);}
 if cap<56{return BUFFER;}if out.is_null(){return INVALID;}unsafe{core::ptr::copy_nonoverlapping(b.as_ptr(),out,56)};56
 })
}
#[no_mangle]pub unsafe extern "C" fn nxfs3_list(p:*const u8,l:u32,index:u32,out:*mut u8,cap:u32)->i32{
 let Some(n)=(unsafe{cpath(p,l)})else{return INVALID;};service(|s|{
 if reserved(n){return RESERVED;}if !s.mounted{return NOT_MOUNTED;}if let Err(e)=dir_exists(&s.active,n){return e;}
 if index>=MAX_ENTRIES as u32{return NOT_FOUND;}let mut last:Option<&[u8]>=None;
 for _ in 0..=index{last=(0..MAX_ENTRIES).filter_map(|i|{let r=rec(&s.active,i);if r[0]==0{return None;}let x=name(r);if parent(x)!=n||last.is_some_and(|p|x<=p){None}else{Some(x)}}).min();if last.is_none(){return NOT_FOUND;}}
 let x=last.unwrap();if cap<x.len() as u32{return BUFFER;}if out.is_null(){return INVALID;}unsafe{core::ptr::copy_nonoverlapping(x.as_ptr(),out,x.len())};x.len() as i32
 })
}
#[no_mangle]pub unsafe extern "C" fn nxfs3_usage(out:*mut u8,cap:u32)->i32{service(|s|{
 if !s.mounted{return NOT_MOUNTED;}if cap<24{return BUFFER;}if out.is_null(){return INVALID;}
 let mut b=[0;24];let mut count=0;let mut bytes=0;for i in 0..MAX_ENTRIES{let r=rec(&s.active,i);if r[0]!=0{count+=1;bytes+=size(r) as u32;}}
 put32(&mut b,0,1);put32(&mut b,4,count);put32(&mut b,8,MAX_ENTRIES as u32);put32(&mut b,12,bytes);put32(&mut b,16,MAX_FILE as u32);put32(&mut b,20,u32::from(s.stage.token!=0));
 unsafe{core::ptr::copy_nonoverlapping(b.as_ptr(),out,24)};24
})}

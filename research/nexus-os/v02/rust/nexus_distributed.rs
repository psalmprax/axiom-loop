//! Host-only localhost TCP service; finite classical parity aggregation.
//! No guest network, GPU, QPU or physical fault-tolerance claim.
use std::{env,fs::{self,OpenOptions,File},io::{self,Read,Write,BufRead,BufReader},
    net::{TcpListener,TcpStream,SocketAddr,Shutdown},path::{Path,PathBuf},
    process::{Child,Command,Stdio},time::{Duration,Instant},thread};
const MAX_N:u64=100_000_000;
const MAX_SHARDS:u64=1024;
const MAX_WORKERS:u64=16;
const BODY:usize=80;
const GHZ_LIMIT:u64=25_000_000;
const GHZ_SEED:u64=42;
const GHZ_MULT:u64=2_685_821_657_736_338_717;
const GHZ_CUT:u64=3_665_983_897;
const FNV_INIT:u64=14_695_981_039_346_656_037;
const FNV_MULT:u64=1_099_511_628_211;
const FRAME:usize=BODY+32;
const K:[u32;64]=[
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
fn sha256(data:&[u8])->[u8;32]{
 let mut d=data.to_vec();let bits=(d.len() as u64)*8;
 d.push(128);while d.len()%64!=56{d.push(0);}d.extend(bits.to_be_bytes());
 let mut h=[0x6a09e667u32,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
 for chunk in d.chunks_exact(64){
 let mut w=[0u32;64];for i in 0..16{w[i]=u32::from_be_bytes(chunk[4*i..4*i+4].try_into().unwrap());}
 for i in 16..64{let s=w[i-15].rotate_right(7)^w[i-15].rotate_right(18)^(w[i-15]>>3);
 let t=w[i-2].rotate_right(17)^w[i-2].rotate_right(19)^(w[i-2]>>10);
 w[i]=w[i-16].wrapping_add(s).wrapping_add(w[i-7]).wrapping_add(t);}
 let [mut a,mut b,mut c,mut dd,mut e,mut f,mut g,mut hh]=h;
 for i in 0..64{let s=e.rotate_right(6)^e.rotate_right(11)^e.rotate_right(25);
 let ch=(e&f)^(!e&g);let t1=hh.wrapping_add(s).wrapping_add(ch).wrapping_add(K[i]).wrapping_add(w[i]);
 let t2=(a.rotate_right(2)^a.rotate_right(13)^a.rotate_right(22)).wrapping_add((a&b)^(a&c)^(b&c));
 hh=g;g=f;f=e;e=dd.wrapping_add(t1);dd=c;c=b;b=a;a=t1.wrapping_add(t2);}
 for(i,x)in [a,b,c,dd,e,f,g,hh].iter().enumerate(){h[i]=h[i].wrapping_add(*x);}
 }let mut out=[0u8;32];for(i,x)in h.iter().enumerate(){out[i*4..i*4+4].copy_from_slice(&x.to_be_bytes());}out
}
fn hmac(key:&[u8;32],data:&[u8])->[u8;32]{
 let mut inner=[0x36u8;64];let mut outer=[0x5cu8;64];
 for i in 0..32{inner[i]^=key[i];outer[i]^=key[i];}
 let mut x=inner.to_vec();x.extend(data);let mut y=outer.to_vec();y.extend(sha256(&x));sha256(&y)
}
fn hex(a:&[u8])->String{a.iter().map(|x|format!("{x:02x}")).collect()}
fn fixed_eq(x:&[u8],y:&[u8])->bool{x.len()==y.len()&&x.iter().zip(y).fold(0u8,|a,(b,c)|a|(b^c))==0}
fn err(s:&str)->io::Error{io::Error::new(io::ErrorKind::InvalidData,s)}
#[derive(Clone,Copy,Debug,PartialEq,Eq)]
struct Msg{kind:u8,session:[u8;16],job:u64,lo:u64,hi:u64,mask:u64,count:u64,end:u64,hash:u64}
impl Msg {
 fn encode(self,key:&[u8;32])->[u8;FRAME]{
 let mut b=[0u8;FRAME];b[..4].copy_from_slice(b"NQDS");b[4]=1;b[5]=self.kind;
 b[8..24].copy_from_slice(&self.session);
 for(i,x)in [self.job,self.lo,self.hi,self.mask,self.count,self.end,self.hash].iter().enumerate(){b[24+8*i..32+8*i].copy_from_slice(&x.to_be_bytes());}
 let mac=hmac(key,&b[..BODY]);b[BODY..].copy_from_slice(&mac);b
 }
 fn decode(b:&[u8;FRAME],key:&[u8;32],session:[u8;16])->io::Result<Self>{
 if &b[..4]!=b"NQDS"||b[4]!=1||!matches!(b[5],1|2|3|4)||b[6]!=0||b[7]!=0||
  !fixed_eq(&b[8..24],&session)||!fixed_eq(&b[BODY..],&hmac(key,&b[..BODY])){return Err(err("frame/session/authentication"));}
 let get=|i:usize|u64::from_be_bytes(b[24+i*8..32+i*8].try_into().unwrap());
 let m=Self{kind:b[5],session,job:get(0),lo:get(1),hi:get(2),mask:get(3),count:get(4),end:get(5),hash:get(6)};
 if m.job>=MAX_SHARDS||m.lo>=m.hi||m.hi>MAX_N||m.count>m.hi-m.lo||((m.kind==1||m.kind==3)&&(m.count!=0||m.end!=0||m.hash!=0))||(m.kind<=2&&(m.end!=0||m.hash!=0))||(m.kind>=3&&(m.hi>GHZ_LIMIT||m.mask!=GHZ_SEED)){return Err(err("frame bounds"));}
 Ok(m)
 }
}
fn enumerate(lo:u64,hi:u64,mask:u64)->u64{(lo..hi).map(|i|((i&mask).count_ones()&1)as u64).sum()}
// Independent exact count below n, via disjoint binary prefixes.
fn prefix(n:u64,mask:u64)->u64{
 let mut count=0;let mut parity=0u32;
 for b in (0..64).rev(){
  let bit=1u64<<b;
  if n&bit!=0 {
    if mask&(bit-1)!=0 {count+=bit/2;} else if parity==1 {count+=bit;}
    parity^=((mask&bit)!=0)as u32;
  }
 }
 count
}
fn expected(lo:u64,hi:u64,mask:u64)->u64{prefix(hi,mask)-prefix(lo,mask)}
fn limits(s:&TcpStream)->io::Result<()>{s.set_read_timeout(Some(Duration::from_secs(3)))?;s.set_write_timeout(Some(Duration::from_secs(3)))?;s.set_nodelay(true)}
fn read_frame(s:&mut TcpStream)->io::Result<[u8;FRAME]>{let mut b=[0;FRAME];s.read_exact(&mut b)?;let mut trailing=[0u8;1];if s.read(&mut trailing)?!=0{return Err(err("trailing frame bytes"));}Ok(b)}
fn worker(fault:&str)->io::Result<()>{
 if !matches!(fault,"none"|"disconnect"|"corrupt"){return Err(err("unknown fault mode"));}
 let mut secret=[0u8;48];io::stdin().read_exact(&mut secret)?;
 let key:[u8;32]=secret[..32].try_into().unwrap();let session:[u8;16]=secret[32..].try_into().unwrap();
 let listener=TcpListener::bind("127.0.0.1:0")?;
 println!("{}",listener.local_addr()?.port());io::stdout().flush()?;
 for stream in listener.incoming(){let Ok(mut s)=stream else{continue};
 if limits(&s).is_err(){continue}
 let Ok(b)=read_frame(&mut s)else{continue};let Ok(mut m)=Msg::decode(&b,&key,session)else{continue};
 if !matches!(m.kind,1|3)||fault=="disconnect"{continue}
 if m.kind==1{m.kind=2;m.count=enumerate(m.lo,m.hi,m.mask);}else{let (count,end,hash)=ghz_range(m.lo,m.hi);m.kind=4;m.count=count;m.end=end;m.hash=hash;}
 if fault=="corrupt"{m.count=if m.count==0{1}else{m.count-1};}
 let _=s.write_all(&m.encode(&key));
 }Ok(())
}
struct Worker{child:Child,addr:SocketAddr}
impl Drop for Worker{fn drop(&mut self){let _=self.child.kill();let _=self.child.wait();}}
fn spawn(secret:&[u8;48],fault:&str)->io::Result<Worker>{
 let mut child=Command::new(env::current_exe()?).args(["worker",fault]).stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn()?;
 let addr=(||{child.stdin.take().ok_or_else(||err("worker stdin"))?.write_all(secret)?;
 let mut line=String::new();BufReader::new(child.stdout.take().ok_or_else(||err("worker stdout"))?).read_line(&mut line)?;
 let port=line.trim().parse::<u16>().map_err(|_|err("worker port"))?;
 if port==0{return Err(err("zero port"))}
 Ok(SocketAddr::from(([127,0,0,1],port)))})();
 match addr{Ok(addr)=>Ok(Worker{child,addr}),Err(e)=>{let _=child.kill();let _=child.wait();Err(e)}}
}
fn request(addr:SocketAddr,m:Msg,key:&[u8;32])->io::Result<u64>{
 let mut s=TcpStream::connect_timeout(&addr,Duration::from_secs(3))?;limits(&s)?;
 s.write_all(&m.encode(key))?;s.shutdown(Shutdown::Write)?;let b=read_frame(&mut s)?;
 let ans=Msg::decode(&b,key,m.session)?;
 if ans.kind!=2||ans.job!=m.job||ans.lo!=m.lo||ans.hi!=m.hi||ans.mask!=m.mask||ans.count!=expected(m.lo,m.hi,m.mask){return Err(err("independent result replay refused"));}
 Ok(ans.count)
}
// Immutable create-new checkpoint. An incomplete/corrupt record refuses; never overwrites.
fn write_new(path:&Path,bytes:&[u8])->io::Result<()>{
 let mut f=OpenOptions::new().write(true).create_new(true).open(path)?;
 f.write_all(bytes)?;f.sync_all()?;File::open(path.parent().ok_or_else(||err("checkpoint parent"))?)?.sync_all()
}
fn read_bounded(path:&Path,max:u64)->io::Result<Vec<u8>>{
 let md=fs::symlink_metadata(path)?;if !md.file_type().is_file()||md.len()>max{return Err(err("checkpoint type/size"));}
 let mut data=Vec::new();File::open(path)?.take(max+1).read_to_end(&mut data)?;
 if data.len()as u64>max{return Err(err("checkpoint size"))}Ok(data)
}
fn immutable_check(path:&Path,bytes:&[u8])->io::Result<bool>{
 match read_bounded(path,bytes.len()as u64){
 Ok(old)=>if old==bytes{Ok(true)}else{Err(err("immutable checkpoint mismatch"))},
 Err(e) if e.kind()==io::ErrorKind::NotFound=>{write_new(path,bytes)?;Ok(false)},
 Err(e)=>Err(e)
 }
}
#[derive(Clone,Copy,Default)]
struct Stats{value:u64,fresh:u64,reused:u64,failed:u64}
fn config_value(args:&[String],name:&str)->io::Result<String>{
 let i=args.iter().position(|x|x==name).ok_or_else(||err("missing CLI argument"))?;
 args.get(i+1).cloned().ok_or_else(||err("missing CLI argument value"))
}
fn parse_num(args:&[String],name:&str)->io::Result<u64>{config_value(args,name)?.parse().map_err(|_|err("invalid CLI integer"))}
fn coordinator(args:&[String])->io::Result<()>{
 let started=Instant::now();
 if args.len()%2!=0{return Err(err("CLI key/value pairs"))}
 let mut flags=std::collections::BTreeSet::new();
 for pair in args.chunks_exact(2){if !matches!(pair[0].as_str(),"--n"|"--mask"|"--workers"|"--shards"|"--checkpoint"|"--fault-first")||!flags.insert(&pair[0]){return Err(err("unknown/duplicate CLI argument"))}}
 let n=parse_num(args,"--n")?;let mask=parse_num(args,"--mask")?;let workers=parse_num(args,"--workers")?;
 let shards=parse_num(args,"--shards")?;
 if n==0||n>MAX_N||!(2..=MAX_WORKERS).contains(&workers)||shards<workers||shards>MAX_SHARDS||shards>n{return Err(err("workload bounds"))}
 let fault=if flags.contains(&"--fault-first".to_string()){config_value(args,"--fault-first")?}else{"none".into()};
 if !matches!(fault.as_str(),"none"|"corrupt"|"disconnect"){return Err(err("fault mode"))}
 let dir=PathBuf::from(config_value(args,"--checkpoint")?);fs::create_dir_all(&dir)?;
 let config=format!("NQDS-CHECKPOINT-v1 parity {} {} {}\n",n,mask,shards);
 let config_hash=hex(&sha256(config.as_bytes()));
 immutable_check(&dir.join("manifest"),config.as_bytes())?;
 let mut secret=[0u8;48];File::open("/dev/urandom")?.read_exact(&mut secret)?;
 let key:[u8;32]=secret[..32].try_into().unwrap();let session:[u8;16]=secret[32..].try_into().unwrap();
 let mut pending=Vec::new();let mut result=Stats::default();
 for job in 0..shards{
 let lo=n*job/shards;let hi=n*(job+1)/shards;
 let m=Msg{kind:1,session,job,lo,hi,mask,count:0,end:0,hash:0};
 let cp=dir.join(format!("shard-{job:04}.txt"));
 let count=expected(lo,hi,mask);
 let record=format!("NQDS-v1 {} {} {} {} {}\n",config_hash,job,lo,hi,count);
 match read_bounded(&cp,512){
 Ok(x)=>{if x!=record.as_bytes(){return Err(err("checkpoint proof mismatch"))}result.reused+=1;result.value+=count;},
 Err(e) if e.kind()==io::ErrorKind::NotFound=>pending.push((m,cp,record)),
 Err(e)=>return Err(e)
 }
 }
 let mut services=Vec::new();
 if !pending.is_empty(){
  for i in 0..workers{services.push(spawn(&secret,if i==0{&fault}else{"none"})?);}
  let addrs:Vec<_>=services.iter().map(|w|w.addr).collect();
  let stats:io::Result<Vec<Stats>>=thread::scope(|scope|{
   let mut handles=Vec::new();
   for i in 0..workers as usize {
    let todo=&pending;let a=&addrs;
    handles.push(scope.spawn(move||->io::Result<Stats>{
     let mut out=Stats::default();
     for(m,cp,record)in todo.iter().skip(i).step_by(workers as usize){
      let mut got=None;
      for retry in 0..workers as usize{
       match request(a[(i+retry)%a.len()],*m,&key){
        Ok(x)=>{got=Some(x);break},Err(_)=>out.failed+=1
       }
      }
      let count=got.ok_or_else(||err("all workers refused/unavailable"))?;
      if count!=expected(m.lo,m.hi,m.mask){return Err(err("result mismatch"))}
      write_new(cp,record.as_bytes())?;out.value+=count;out.fresh+=1;
     }Ok(out)
    }));
   }
   handles.into_iter().map(|h|h.join().map_err(|_|err("worker supervisor panic"))?).collect()
  });
  for row in stats?{result.value+=row.value;result.fresh+=row.fresh;result.failed+=row.failed;}
 }
 drop(services);
 let run_ns=started.elapsed().as_nanos();let t=Instant::now();
 // Independent closed-form whole-domain proof and equal-work serial enumeration.
 let exact=expected(0,n,mask);let oracle_ns=t.elapsed().as_nanos();
 let t=Instant::now();let serial=std::hint::black_box(enumerate(0,std::hint::black_box(n),std::hint::black_box(mask)));
 let serial_ns=t.elapsed().as_nanos();
 if result.value!=exact||serial!=exact||result.fresh+result.reused!=shards{return Err(err("total witness mismatch"))}
 println!("{{\"scope\":\"host_loopback_classical_parity\",\"n\":{},\"mask\":{},\"workers\":{},\"shards\":{},\"count\":{},\"fresh\":{},\"reused\":{},\"worker_refusals\":{},\"run_ns_including_spawn_network_checkpoint\":{},\"serial_equal_work_ns\":{},\"whole_oracle_ns\":{},\"checkpoint_config_sha256\":\"{}\"}}",
 n,mask,workers,shards,result.value,result.fresh,result.reused,result.failed,run_ns,serial_ns,oracle_ns,config_hash);
 Ok(())
}
fn selftest()->io::Result<()>{
 assert_eq!(hex(&sha256(b"abc")),"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
 let key=[0x0bu8;32]; // Independent Python hashlib cross-check in test client.
 println!("{}",hex(&hmac(&key,b"Hi There")));
 for n in 0..512{for mask in [0,1,2,7,53,u64::MAX]{assert_eq!(prefix(n,mask),enumerate(0,n,mask));}}
 let m=Msg{kind:1,session:[7;16],job:0,lo:0,hi:32,mask:15,count:0,end:0,hash:0};
 let mut b=m.encode(&key);assert_eq!(Msg::decode(&b,&key,m.session)?,m);
 b[24]^=1;assert!(Msg::decode(&b,&key,m.session).is_err());
 assert!(Msg::decode(&m.encode(&key),&key,[8;16]).is_err());
 Ok(())
}
// Exact stream from existing NEXUS ABI-2 reference: 40-wire biased GHZ,
// seed42, xorshift64*, high32 cutoff, per-word FNV64; no joint 10M-qubit state.
fn ghz_transition(mut x:u64)->u64{x^=x>>12;x^=x<<25;x^=x>>27;x}
fn ghz_apply(m:&[u64;64],mut x:u64)->u64{
 let mut y=0;while x!=0{y^=m[x.trailing_zeros()as usize];x&=x-1;}y
}
fn ghz_jump(mut x:u64,mut n:u64)->u64{
 let mut m=std::array::from_fn(|i|ghz_transition(1u64<<i));
 while n!=0{if n&1!=0{x=ghz_apply(&m,x)}n>>=1;if n!=0{let a=m;m=std::array::from_fn(|i|ghz_apply(&a,a[i]));}}x
}
fn ghz_range(lo:u64,hi:u64)->(u64,u64,u64){
 let mut st=ghz_jump(GHZ_SEED,lo);let mut one=0;let mut hash=FNV_INIT;
 for _ in lo..hi{st=ghz_transition(st);let bit=(st.wrapping_mul(GHZ_MULT)>>32)>=GHZ_CUT;
 one+=u64::from(bit);hash=(hash^if bit{(1u64<<40)-1}else{0}).wrapping_mul(FNV_MULT);}
 (one,st,hash)
}
// Independent serial direct traversal (no jump implementation); reconstruct both
// each local reset-FNV and whole ordered FNV in one pass. No false hash merge.
fn ghz_reference(n:u64,shards:u64)->(Vec<(u64,u64,u64)>,u64){
 let mut state=GHZ_SEED;let mut whole=FNV_INIT;let mut out=Vec::new();
 for j in 0..shards{let mut one=0;let mut hash=FNV_INIT;
 for _ in n*j/shards..n*(j+1)/shards{
 state^=state>>12;state^=state<<25;state^=state>>27;
 // Integer prefix threshold checked by Python isqrt and existing Rust exact sign.
 let word=if state.wrapping_mul(GHZ_MULT)>>32>=GHZ_CUT{one+=1;(1u64<<40)-1}else{0};
 hash=(hash^word).wrapping_mul(FNV_MULT);whole=(whole^word).wrapping_mul(FNV_MULT);
 }out.push((one,state,hash));}(out,whole)
}
fn ghz_request(addr:SocketAddr,m:Msg,key:&[u8;32],truth:(u64,u64,u64))->io::Result<()>{
 let mut s=TcpStream::connect_timeout(&addr,Duration::from_secs(3))?;limits(&s)?;
 s.write_all(&m.encode(key))?;s.shutdown(Shutdown::Write)?;
 let ans=Msg::decode(&read_frame(&mut s)?,key,m.session)?;
 if ans.kind!=4||ans.job!=m.job||ans.lo!=m.lo||ans.hi!=m.hi||ans.mask!=GHZ_SEED||(ans.count,ans.end,ans.hash)!=truth{return Err(err("GHZ shard replay mismatch"))}Ok(())
}
fn ghz_local_child(lo:u64,hi:u64)->io::Result<()>{
 if lo>=hi||hi>GHZ_LIMIT{return Err(err("GHZ local range bounds"))}let (one,end,hash)=ghz_range(lo,hi);println!("{one} {end} {hash}");Ok(())
}
fn ghz_local(lo:u64,hi:u64,truth:(u64,u64,u64))->io::Result<()>{
 let output=Command::new(env::current_exe()?).args(["ghz-worker",&lo.to_string(),&hi.to_string()]).output()?;
 if !output.status.success(){return Err(err("local GHZ worker failed"))}
 let s=std::str::from_utf8(&output.stdout).map_err(|_|err("local GHZ utf8"))?;
 let vals:Vec<u64>=s.split_whitespace().map(|x|x.parse::<u64>().map_err(|_|err("local GHZ parse"))).collect::<io::Result<_>>()?;
 if vals.as_slice()!=[truth.0,truth.1,truth.2]{return Err(err("local GHZ replay mismatch"))}Ok(())
}
fn ghz_coordinator(args:&[String],network:bool)->io::Result<()>{
 let started=Instant::now();
 if args.len()%2!=0{return Err(err("CLI key/value pairs"))}
 let mut flags=std::collections::BTreeSet::new();
 for pair in args.chunks_exact(2){if !matches!(pair[0].as_str(),"--n"|"--workers"|"--shards"|"--checkpoint"|"--fault-first")||!flags.insert(&pair[0]){return Err(err("invalid GHZ CLI flags"))}}
 let n=parse_num(args,"--n")?;let workers=parse_num(args,"--workers")?;let shards=parse_num(args,"--shards")?;
 if n==0||n>GHZ_LIMIT||!(2..=MAX_WORKERS).contains(&workers)||shards<workers||shards>MAX_SHARDS||shards>n{return Err(err("GHZ workload bounds"))}
 let fault=if flags.contains(&"--fault-first".to_string()){config_value(args,"--fault-first")?}else{"none".into()};
 if !matches!(fault.as_str(),"none"|"disconnect"|"corrupt")||(!network&&fault!="none"){return Err(err("GHZ fault mode"))}
 let dir=PathBuf::from(config_value(args,"--checkpoint")?);fs::create_dir_all(&dir)?;
 let config=format!("NQDS-CHECKPOINT-v1 GHZ40 seed42 xorshift64star cutoff3665983897 fnv64 {} {}\n",n,shards);
 let config_hash=hex(&sha256(config.as_bytes()));immutable_check(&dir.join("manifest"),config.as_bytes())?;
 let t=Instant::now();let (truth,whole_hash)=ghz_reference(std::hint::black_box(n),shards);
 let reference_ns=t.elapsed().as_nanos();let one:u64=truth.iter().map(|x|x.0).sum();
 let mut secret=[0u8;48];File::open("/dev/urandom")?.read_exact(&mut secret)?;
 let key:[u8;32]=secret[..32].try_into().unwrap();let session:[u8;16]=secret[32..].try_into().unwrap();
 let mut pending=Vec::new();let mut reused=0u64;
 for job in 0..shards{
  let lo=n*job/shards;let hi=n*(job+1)/shards;let tr=truth[job as usize];
  let cp=dir.join(format!("shard-{job:04}.txt"));
  let record=format!("NQDS-GHZ-v1 {} {} {} {} {} {} {}\n",config_hash,job,lo,hi,tr.0,tr.1,tr.2);
  match read_bounded(&cp,512){
   Ok(x)=>{if x!=record.as_bytes(){return Err(err("GHZ checkpoint proof mismatch"))}reused+=1},
   Err(e) if e.kind()==io::ErrorKind::NotFound=>pending.push((Msg{kind:3,session,job,lo,hi,mask:GHZ_SEED,count:0,end:0,hash:0},tr,cp,record)),
   Err(e)=>return Err(e)
  }
 }
 let mut services=Vec::new();let mut refusals=0u64;
 if !pending.is_empty(){
  if network{for i in 0..workers{services.push(spawn(&secret,if i==0{&fault}else{"none"})?);}}
  let addrs:Vec<_>=services.iter().map(|x|x.addr).collect();
  let stats:io::Result<Vec<u64>>=thread::scope(|scope|{
   let mut handles=Vec::new();
   for i in 0..workers as usize{
    let todo=&pending;let a=&addrs;
    handles.push(scope.spawn(move||->io::Result<u64>{
     let mut refused=0;
     for(m,tr,cp,record)in todo.iter().skip(i).step_by(workers as usize){
      if network{
       let mut ok=false;
       for retry in 0..a.len(){if ghz_request(a[(i+retry)%a.len()],*m,&key,*tr).is_ok(){ok=true;break}else{refused+=1;}}
       if !ok{return Err(err("all GHZ workers refused"))}
      }else{ghz_local(m.lo,m.hi,*tr)?;}
      write_new(cp,record.as_bytes())?;
     }Ok(refused)
    }));
   }
   handles.into_iter().map(|h|h.join().map_err(|_|err("GHZ supervisor panic"))?).collect()
  });
  refusals=stats?.iter().sum();
 }
 drop(services);let run_ns=started.elapsed().as_nanos();
 println!("{{\"scope\":\"GHZ40_abi2_seed42_host_structured_stream\",\"backend\":\"{}\",\"preparations\":{},\"logical_slots\":{},\"workers\":{},\"shards\":{},\"zero\":{},\"one\":{},\"serial_fnv64\":\"{}\",\"fresh\":{},\"reused\":{},\"worker_refusals\":{},\"run_ns_including_spawn_network_checkpoint_replay\":{},\"serial_independent_reference_ns\":{},\"verified_shards\":{},\"config_sha256\":\"{}\"}}",
 if network{"loopback_tcp"}else{"local_subprocess"},n,n*40,workers,shards,n-one,one,whole_hash,pending.len(),reused,refusals,run_ns,reference_ns,shards,config_hash);
 Ok(())
}

fn probe() -> io::Result<()> {
    // Host device visibility is not an execution receipt. Never select a hardware
    // backend on the basis of an executable/device path alone.
    let path=env::var_os("PATH").unwrap_or_default();
    let command_exists=|name:&str| env::split_paths(&path).any(|p|p.join(name).is_file());
    let cuda_device=Path::new("/dev/nvidiactl").exists();
    let cuda_tool=command_exists("nvidia-smi");
    let vmware=command_exists("vmware")||command_exists("vmrun");
    let kvm=Path::new("/dev/kvm").exists();
    println!("{{\"scope\":\"host_visibility_only\",\"cuda_device_visible\":{},\"cuda_tool_visible\":{},\"cuda_admitted\":false,\"cuda_reason\":\"no executed device-specific verified workload\",\"qpu_admitted\":false,\"qpu_reason\":\"no validated hardware connector or device workload\",\"vmware_tool_visible\":{},\"vmware_admitted\":false,\"kvm_device_visible\":{},\"vmware_reason\":\"no VMware guest boot receipt\",\"host_loopback_cpu_supported\":true}}",cuda_device,cuda_tool,vmware,kvm);
    Ok(())
}

fn main(){
 let args:Vec<String>=env::args().skip(1).collect();
 let r=match args.first().map(String::as_str){Some("worker") if args.len()==2=>worker(&args[1]),Some("run")=>coordinator(&args[1..]),Some("ghz")=>ghz_coordinator(&args[1..],true),Some("ghz-local")=>ghz_coordinator(&args[1..],false),Some("ghz-worker") if args.len()==3=>args[1].parse::<u64>().map_err(|_|err("GHZ lo")).and_then(|lo|args[2].parse::<u64>().map_err(|_|err("GHZ hi")).and_then(|hi|ghz_local_child(lo,hi))),Some("selftest") if args.len()==1=>selftest(),Some("probe") if args.len()==1=>probe(),_=>Err(err("usage: nexus-distributed run --n N --mask M --workers K --shards S --checkpoint DIR [--fault-first corrupt|disconnect]"))};
 if let Err(e)=r{eprintln!("refused: {e}");std::process::exit(2)}
}

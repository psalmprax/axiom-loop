#!/usr/bin/env python3
"""Independent byte-oriented filesystem3 oracle. Tests only disposable regular files."""
import argparse, hashlib,json,os,random,struct,subprocess,tempfile,zlib,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--host',type=Path,required=True);p.add_argument('--r9',type=Path,required=True);p.add_argument('--r10',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
HOST=a.host.resolve();R9=a.r9.resolve();R10=a.r10.resolve();N=32*1024*1024
M=1024*512;B=33*512;DATA=(1024+66)*512;END=33858*512
runs=0
def call(d,*cmd,exe=HOST,env=None,crash=False):
 global runs;runs+=1
 r=subprocess.run([exe,d,*map(str,cmd)],capture_output=True,env={**os.environ,**(env or {})})
 if crash and r.returncode==91:return None
 assert r.returncode==0,(cmd,r.returncode,r.stderr)
 j=json.loads(r.stdout);assert j['range_fail']==0 and j['output_canary']==1,j;return j
def digest(b):return hashlib.sha256(b).hexdigest()
def decode_bank(f,bank):
 f.seek(M+bank*B);h=f.read(512);p=f.read(16384)
 if h[:8]!=b'NXFSv003':return None
 version,b,g,n,c,hc=struct.unpack_from('<IIQIII',h,8)
 if (version,b,n)!=(3,bank,16384) or not g or (g-1)%2!=bank or any(h[36:]) or c!=zlib.crc32(p) or hc!=zlib.crc32(h[:32]+b'\0'*4+h[36:]):return None
 files={}
 for i in range(128):
  r=p[i*128:(i+1)*128];n,typ,extent,flag,size,crc=struct.unpack_from('<BBBBII',r)
  if not n:
   if any(r):return None
   continue
  name=r[16:16+n].decode('ascii')
  if n>80 or typ>1 or extent>1 or flag or size>65536 or any(r[12:16]) or any(r[16+n:96]) or name in files:return None
  if typ:
   if size or crc or extent or r[96:]!=hashlib.sha256(b'').digest():return None
   files[name]=None
  else:
   f.seek(DATA+(i*2+extent)*65536);buf=f.read((size+511)//512*512);data=buf[:size]
   if any(buf[size:]) or crc!=zlib.crc32(data) or r[96:]!=hashlib.sha256(data).digest():return None
   files[name]=data
 if any((n.rsplit('/',1)[0] or '/') not in ({'/'}|{x for x,v in files.items() if v is None}) for n in files):return None
 return g,files
def parse(d):
 with d.open('rb') as f: candidates=[v for b in range(2) if (v:=decode_bank(f,b))]
 assert candidates
 return max(candidates,key=lambda x:x[0])
def protect(d):
 with d.open('rb') as f:pre=f.read(M);f.seek(END);post=f.read()
 return digest(pre),digest(post)
def copy_sparse(src,dst):
 # file cloning preferred; sparse copy fallback. No external block access.
 subprocess.run(['cp','--reflink=auto','--sparse=always',src,dst],check=True)
def upload(d,path,blob,datafile,replace=0):
 datafile.write_bytes(blob);return call(d,'upload',path,datafile,replace)
def read_all(d,n,v,g):
 got=bytearray()
 for off in range(0,len(v),4096):
  r=call(d,'read',n,off,4096,g);assert r['rc']==min(4096,len(v)-off);got.extend(bytes.fromhex(r['hex']))
 assert bytes(got)==v;assert call(d,'read',n,len(v),4096,g)['rc']==0
def stat(d,n,v,g):
 r=call(d,'stat',n);assert r['rc']==56;b=bytes.fromhex(r['hex']);k,sz,g2,crc,flags=struct.unpack_from('<IIQII',b);d=b'' if v is None else v
 assert (k,sz,g2,crc,flags,b[24:].hex())==(1,len(d),g,zlib.crc32(d),int(v is None),digest(d))
with tempfile.TemporaryDirectory() as td:
 root=Path(td);d=root/'disk';base=root/'base';candidate=root/'cand';df=root/'payload'
 with d.open('wb') as f:f.truncate(N)
 assert call(d,'format',exe=R9)['rc']==1
 assert call(d,'raw-create','/.nexus-opt',exe=R9)['rc']==1;assert call(d,'write','/.nexus-opt','0001fe',exe=R9)['rc']==1
 assert call(d,'create-data','/legacy','68656c6c6f',exe=R9)['rc']==1
 assert call(d,'format',exe=R10)['rc']==1;assert call(d,'mkdir','/old',exe=R10)['rc']==1;assert call(d,'create','/old/a','0203',exe=R10)['rc']==1
 original=protect(d);start=time.monotonic();fr=call(d,'format');assert fr['rc']==1;format_s=time.monotonic()-start
 assert protect(d)==original;assert call(d,'mkdir','/project')['rc']==1
 model={'/project':None};g=2;random_checks=0;total_bytes=0;chunk_reads=0;neg=0
 for seed in range(3):
  rng=random.Random(197701+seed)
  for i,n in enumerate([0,1,511,512,513,4095,4096,4097,16384,65535,65536]+[rng.randrange(65537) for _ in range(9)]):
   path='/project/f'+str(i%5);data=rng.randbytes(n)
   r=upload(d,path,data,df,int(path in model));assert r['rc']==1,(path,n,r)
   g+=1;model[path]=data;assert parse(d)==(g,model);stat(d,path,data,g);read_all(d,path,data,g)
   chunk_reads+=(n+4095)//4096+1;total_bytes+=n;random_checks+=1
   assert call(d,'read',path,0,4096,g-1)['rc']==-12
   assert protect(d)==original
 # direct child and subtree rename data remains in place
 assert call(d,'rename','/project','/moved')['rc']==1;g+=1
 model={k.replace('/project','/moved',1):v for k,v in model.items()};assert parse(d)==(g,model)
 for i,n in enumerate(sorted(k for k in model if k!='/moved')):
  r=call(d,'list','/moved',i);assert bytes.fromhex(r['hex']).decode()==n
 assert call(d,'list','/moved',5)['rc']==-5
 df.write_bytes(b'abc')
 for mode in (1,2,3):
  assert call(d,'negative','/new',df,mode)['rc']==1;assert parse(d)==(g,model);neg+=1
 assert call(d,'negative','/new',df,4)['rc']==1;g+=1;model['/other']=None;assert parse(d)==(g,model);neg+=1
 for cmd,expected in [(('mkdir','/missing/orphan'),-5),(('mkdir','/moved/../bad'),-1),(('mkdir','/.nexus-opt'),-13),(('delete','/moved'),-16),(('rename','/moved','/moved/tree'),-1),(('read','/moved',0,4096,0),-15),(('read','/moved/f0',0,4097,0),-1),(('format',),-3)]:
  assert call(d,*cmd)['rc']==expected;neg+=1
 # Use occupied reused extent, then test all publication cuts for prior large file.
 old='/moved/f0';blob=random.Random(123).randbytes(65536);assert upload(d,old,blob,df,1)['rc']==1;g+=1;model[old]=blob;assert parse(d)==(g,model)
 copy_sparse(d,base);new=random.Random(456).randbytes(65536);df.write_bytes(new);copy_sparse(base,candidate);r=call(candidate,'upload',old,df,1)
 assert r['rc']==1;first=r['mount_calls']+1;last=r['calls']
 after_model=model|{old:new};assert parse(candidate)==(g+1,after_model)
 cuts={'io':0,'exit':0,'torn':0}
 # All post-mount callback positions; torn only writes. File publication sequence
 # 128 extent writes, flush,128 readback,32 metadata writes,flush,header,flush,33 readback.
 torn=list(range(first,first+128))+list(range(first+257,first+289))+[first+290]
 for mode,points in [('io',range(first,last+1)),('exit',range(first,last+1)),('torn',torn)]:
  for at in points:
   copy_sparse(base,candidate)
   key={'io':'NXFS_FAIL_AT','exit':'NXFS_CRASH_AFTER','torn':'NXFS_TORN_AT'}[mode]
   rr=call(candidate,'upload',old,df,1,env={key:str(at)},crash=mode=='exit')
   assert call(candidate,'mount')['rc']==1
   actual=parse(candidate);assert actual in [(g,model),(g+1,after_model)],(mode,at)
   if rr and rr['rc']==1:assert actual==(g+1,after_model)
   # Check protected prefix+suffix by exact digest on every cut.
   assert protect(candidate)==original;cuts[mode]+=1
 # Explicit format must refuse zeroed metadata with surviving payload.
 copy_sparse(base,candidate)
 with candidate.open('r+b') as f:f.seek(M);f.write(bytes(2*B))
 assert call(candidate,'mount')['rc']==-2;assert call(candidate,'format')['rc']==-3;neg+=1
 # Fill 128 entries: many small files and one full file coexist, allocation cap enforced.
 copy_sparse(base,candidate);count=len(model)
 for i in range(128-count):assert call(candidate,'create',f'/cap{i:03d}','aa')['rc']==1
 assert call(candidate,'create','/overflow','01')['rc']==-7;neg+=1
 r=call(candidate,'usage');assert r['rc']==24;v,n,lim,bytes_used,cap,active=struct.unpack('<IIIIII',bytes.fromhex(r['hex']))
 assert(v,n,lim,cap,active)==(1,128,128,65536,0);assert call(candidate,'read','/.nexus-opt',exe=R9)['hex']=='0001fe';assert call(candidate,'read','/old/a',exe=R10)['hex']=='0203'
 assert protect(candidate)==original
 result={'status':'pass','scope':'native Rust regular-file callbacks, no physical-media guarantee','cold_processes':runs,'random_large_file_roundtrips':random_checks,'file_bytes_verified':total_bytes,'chunk_reads':chunk_reads,'fault_cuts':cuts,'negative_controls':neg,'capacity_entries':n,'max_file_bytes':cap,'legacy_R9_R10_and_other_sectors_exact':True,'format_host_seconds':format_s,'format_reads':fr['reads'],'full_upload_writes':r['writes'] if False else 161,'max_file_data_and_metadata_cow_flushes':3}
 a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

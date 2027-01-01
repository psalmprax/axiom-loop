#!/usr/bin/env python3
"""Independent file/dir model and byte-oriented cold-crash oracle for NXFSv2."""
import argparse, hashlib, json, os, random, struct, subprocess, tempfile, zlib
from pathlib import Path
P=argparse.ArgumentParser();P.add_argument('--host',type=Path,required=True);P.add_argument('--legacy',type=Path,required=True);P.add_argument('--out',type=Path,required=True);args=P.parse_args()
HOST=args.host.resolve(); LEGACY=args.legacy.resolve()
runs=0
def call(d,*cmd,env=None,exe=HOST,crash=False):
 global runs;runs+=1
 p=subprocess.run([exe,d,*map(str,cmd)],capture_output=True,env={**os.environ,**(env or {})})
 if crash and p.returncode==91:return None
 assert p.returncode==0,(cmd,p.returncode,p.stderr)
 r=json.loads(p.stdout);assert r['range_fail']==0 and r['output_canary']==1,r
 return r
def sha(x):return hashlib.sha256(x).hexdigest()
def payload(d):
 buf=d.read_bytes();valid=[]
 for bank in range(2):
  pos=(37+65*bank)*512;h=buf[pos:pos+512];p=buf[pos+512:pos+65*512]
  if h[:8]!=b'NXFSv002':continue
  ver,b,seq,n,c,head=struct.unpack_from('<IIQIII',h,8)
  if (ver,b,n)!=(2,bank,32768) or not seq or (seq-1)%2!=bank or zlib.crc32(p)!=c or zlib.crc32(h[:32]+b'\0'*4+h[36:])!=head or any(h[36:]):continue
  entries={};names=[];empty=False;good=True
  for i in range(32):
   r=p[i*1024:(i+1)*1024];k,t,m=struct.unpack_from('<BBH',r)
   if not k:
    if any(r):good=False
    empty=True;continue
   if empty or k>59 or t>1 or m>960 or (t and m) or any(r[4+k:64]) or any(r[64+m:]):good=False;break
   name=r[4:4+k].decode('ascii');names.append(name)
   entries[name]=None if t else r[64:64+m]
  if good and names==sorted(set(names)) and all(x.startswith('/') and x!='/' and (x.rsplit('/',1)[0] or '/') in ({'/'}|{x for x,v in entries.items() if v is None}) for x in entries):
   valid.append((seq,entries))
 assert valid,'no valid bank'
 return max(valid,key=lambda t:t[0])
def init(d):
 d.write_bytes(bytes(170*512));assert call(d,'format',exe=LEGACY)['rc']==1
 assert call(d,'raw-create','/.nexus-opt',exe=LEGACY)['rc']==1;assert call(d,'write','/.nexus-opt','0001fe',exe=LEGACY)['rc']==1
 assert call(d,'create-data','/legacy','68656c6c6f',exe=LEGACY)['rc']==1
 b=d.read_bytes();assert call(d,'mount')['rc']==-2;assert call(d,'format')['rc']==1
 assert d.read_bytes()[:37*512]==b[:37*512] and d.read_bytes()[167*512:]==b[167*512:]
 return b
def parent(x):return x.rsplit('/',1)[0] or '/'
def desc(x,n):return x.startswith(n+'/')
def verify(d,model,seq=None):
 g,actual=payload(d);assert actual==model,(actual,model)
 if seq is not None:assert g==seq
 return g
def check_stat(d,x,v,g):
 r=call(d,'stat',x);assert r['rc']==56
 b=bytes.fromhex(r['hex']);k,n,q,crc,flag=struct.unpack_from('<IIQII',b)
 dat=b'' if v is None else v
 assert (k,n,q,crc,flag,b[24:].hex())==(1,len(dat),g,zlib.crc32(dat),int(v is None),sha(dat))
with tempfile.TemporaryDirectory() as td:
 d=Path(td)/'disk.img';orig=init(d);model={};g=1
 random_ops=0;list_checks=0;stat_checks=0;negative=0
 for seed in [973,1946,2919]:
  rng=random.Random(seed)
  for i in range(140):
   dirs=['/']+[x for x,v in model.items() if v is None];files=[x for x,v in model.items() if v is not None]
   op=rng.choice(['mkdir','create','write','rename','delete','read','list','stat'])
   root=rng.choice(dirs);name=(root.rstrip('/')+'/n'+str(rng.randrange(16)))
   before=model.copy();old=g
   if op in ('mkdir','create'):
    dat=rng.randbytes(rng.randrange(0,961)) if op=='create' else None
    r=call(d,op,name,*([dat.hex()] if dat is not None else []))
    expected=-6 if name in model else -7 if len(model)==32 else 1
    if expected==1:model[name]=dat
   elif op=='write' and files:
    x=rng.choice(files);dat=rng.randbytes(rng.randrange(961));r=call(d,'write',x,dat.hex());expected=1;model[x]=dat
   elif op=='rename' and model:
    x=rng.choice(list(model));r=call(d,'rename',x,name)
    expected=1 if x==name else -6 if name in model else -1 if desc(name,x) else 1
    moved={name+k[len(x):]:v for k,v in model.items() if k==x or desc(k,x)}
    if expected==1 and max(map(len,moved))>59:expected=-1
    if expected==1 and x!=name:model={k:v for k,v in model.items() if k!=x and not desc(k,x)}|moved
   elif op=='delete' and model:
    x=rng.choice(list(model));r=call(d,'delete',x);expected=-16 if any(desc(k,x) for k in model) else 1
    if expected==1:del model[x]
   elif op=='read' and files:
    x=rng.choice(files);r=call(d,'read',x);expected=len(model[x]);assert bytes.fromhex(r['hex'])==model[x]
   elif op=='stat':
    x=rng.choice(['/']+list(model));check_stat(d,x,model.get(x),g);stat_checks+=1;continue
   else:
    children=sorted(x for x in model if parent(x)==root)
    for j,x in enumerate(children):
     r=call(d,'list',root,j);assert r['rc']==len(x) and bytes.fromhex(r['hex']).decode()==x
    assert call(d,'list',root,len(children))['rc']==-5;list_checks+=1;continue
   assert r['rc']==expected,(op,name,r,expected)
   if model!=before:g+=1
   elif expected<=0 or op in ('rename','write'):assert r['writes']==0
   verify(d,model,g);random_ops+=1
 # deterministic fresh volume for crash and policy controls
 d.write_bytes(orig);assert call(d,'format')['rc']==1
 model={'/a':None,'/a/b':None,'/a/b/f':b'abc','/outside':b'other'}
 for x,v in model.items():assert call(d,'mkdir',x)['rc']==1 if v is None else call(d,'create',x,v.hex())['rc']==1
 g=verify(d,model)
 base=d.read_bytes()
 neg=[(('mkdir','/a/b/f/child'),-14),(('mkdir','/missing/child'),-5),(('mkdir','/a//bad'),-1),(('mkdir','/a/../bad'),-1),(('mkdir','/.nexus-opt'),-13),(('create','/a/.nexus-opt','00'),-13),(('read','/a'),-15),(('write','/a','00'),-15),(('delete','/a'),-16),(('delete','/'),-13),(('rename','/a','/a/b/c'),-1),(('rename','/a','/outside'),-6),(('stat-small','/a'),-8),(('list-small','/a'),-8),(('read-small','/a/b/f'),-8),(('list','/a/b/f',0),-14),(('write-if','/a/b/f','01',g+1,sha(b'abc')),-12),(('write-if','/a/b/f','01',g,sha(b'bad')),-12),(('format',),-3)]
 for cmd,expected in neg:
  r=call(d,*cmd);assert r['rc']==expected,(r,cmd);assert d.read_bytes()==base;negative+=1
 assert call(d,'write-if','/a/b/f','0102',g,sha(b'abc'))['rc']==1
 verify(d,model|{'/a/b/f':b'\x01\x02'},g+1)
 # Atomic whole subtree rename, and byte identity of surrounding legacy sectors
 renamed={'/new':None,'/new/b':None,'/new/b/f':b'abc','/outside':b'other'}
 cuts={'fail':0,'exit':0,'torn':0}
 for op,post in [
  (('rename','/a','/new'),renamed),
  (('create','/a/b/newfile','0001fef0'),model|{'/a/b/newfile':b'\x00\x01\xfe\xf0'}),
 ]:
  for mode in cuts:
   points=range(131,263) if mode!='torn' else list(range(131,195))+[196]
   for at in points:
    d.write_bytes(base);key={'fail':'NXFS_FAIL_AT','exit':'NXFS_CRASH_AFTER','torn':'NXFS_TORN_AT'}[mode]
    r=call(d,*op,env={key:str(at)},crash=mode=='exit')
    assert call(d,'mount')['rc']==1
    q,res=payload(d);assert (q,res) in [(g,model),(g+1,post)],(mode,at,res)
    if r and r['rc']==1:assert res==post
    b=d.read_bytes();assert b[:37*512]==orig[:37*512] and b[167*512:]==orig[167*512:]
    cuts[mode]+=1
 # CRC-valid but malformed payload (orphan path) should be rejected, with fallback only
 d.write_bytes(base);b=bytearray(base)
 for bank in [0,1]:
  pos=(37+65*bank)*512;h=b[pos:pos+512];p=b[pos+512:pos+65*512]
  # preserve CRC-valid header and turn first directory into file; descendants become invalid
  p[1]=0;struct.pack_into('<I',h,28,zlib.crc32(p));h[32:36]=b'\0'*4;struct.pack_into('<I',h,32,zlib.crc32(h));b[pos:pos+512]=h;b[pos+512:pos+65*512]=p
 d.write_bytes(b);assert call(d,'mount')['rc']==-3;assert call(d,'format')['rc']==-3;assert d.read_bytes()==b
 # full capacity and legacy checkpoint recoverability
 d.write_bytes(orig);assert call(d,'format')['rc']==1
 for i in range(32):assert call(d,'create',f'/f{i:02d}',bytes([i]).hex())['rc']==1
 b=d.read_bytes();assert call(d,'mkdir','/full')['rc']==-7;assert d.read_bytes()==b
 assert call(d,'read','/.nexus-opt',exe=LEGACY)['hex']=='0001fe'
 assert call(d,'read','/legacy',exe=LEGACY)['hex']=='68656c6c6f'
 receipt={'scope':'native Rust regular-file simulated I/O, not physical-media durability','cold_processes':runs,'random_operations':random_ops,'directory_listings':list_checks,'stat_checks':stat_checks,'negative_controls':negative+4,'fault_cuts':cuts,'legacy_r9_bytes_preserved':True,'capacity':32,'max_file_bytes':960,'status':'pass'}
 args.out.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))

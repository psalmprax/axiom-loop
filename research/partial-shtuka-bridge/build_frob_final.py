"""Complete native fixed Frobenius bridge conjugation of Integrated R39+ or 889Q multirow.
Exact GF(2^12) F(x)=x^2, nonzero labels j->2j modulo4095, inverse-dual mask.
All raw classical operands (targets and guards) relabelled; external ABI unchanged.
"""
import argparse,hashlib,json,mmap,struct
from pathlib import Path
import numpy as np
Q=4096;M=4095;D=12;N=70
PIN='1f0d4f672f78b054763acd2f974cebe701a58d15186b941cd9482cf68d13d5ca'
MULTIROW='0323d463dde56f7213a1ef462ea15a02943814d2a8736347a993042d6b3e6606'
def mul(a,b):
 c=0
 while b:
  if b&1:c^=a
  b>>=1;a<<=1
  if a&Q:a^=0x1053
 return c
def fpower(v,k):
 for _ in range(k%12):v=mul(v,v)
 return v
def apply(cols,x):
 y=0
 for j,c in enumerate(cols):
  if x>>j&1:y^=c
 return y
def transpose(cols):return [sum(((v>>i)&1)<<j for j,v in enumerate(cols))for i in range(len(cols))]
def lin_ops(cols):
 n=len(cols);rows=transpose(cols);ops=[]
 for i in range(n):
  p=next(j for j in range(i,n)if rows[j]>>i&1)
  if p!=i:rows[p],rows[i]=rows[i],rows[p];ops.extend([(i,p),(p,i),(i,p)])
  for j in range(n):
   if j!=i and rows[j]>>i&1:rows[j]^=rows[i];ops.append((i,j))
 assert rows==[1<<i for i in range(n)];out=list(reversed(ops))
 for j in range(n):
  v=1<<j
  for a,b in out:v^=((v>>a)&1)<<b
  assert v==cols[j]
 return out
def sha(path):
 with open(path,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def matrices(k):
 f=[fpower(1<<j,k)for j in range(D)];fi=[fpower(1<<j,-k)for j in range(D)];dual=transpose(fi);duali=transpose(f)
 for x in range(Q):
  assert apply(f,x)==fpower(x,k) and apply(fi,apply(f,x))==x and apply(duali,apply(dual,x))==x
 for i in range(D):
  for j in range(D):assert (f[i]&dual[j]).bit_count()%2==int(i==j)
 # Independent exponential field enumeration, all forward and inverse label identities.
 anti=[1]
 for _ in range(M-1):anti.append(mul(anti[-1],2))
 assert len(set(anti))==M and mul(anti[-1],2)==1
 t=pow(2,k%12,M);ti=pow(t,-1,M);dest=[t*j%M for j in range(M)]
 assert len(set(dest))==M and all(fpower(anti[j],k)==anti[dest[j]] and ti*dest[j]%M==j for j in range(M))
 return f,fi,dual,duali,t,ti,dest

def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('receipt',type=Path);p.add_argument('--power',type=int,default=1);p.add_argument('--virtualize',action='store_true');p.add_argument('--schedule',type=Path);a=p.parse_args();k=a.power%12;assert 0<k<12
 with a.source.open('rb') as raw:
  native_width=struct.unpack_from('<I',raw.read(24),20)[0]
 ident=sha(a.source);assert (ident,native_width) in {(PIN,900),(MULTIROW,889)},'wrong source exact SHA';assert not a.out.exists()
 f,fi,du,dui,t,ti,dest=matrices(k);qo=lin_ops(f);co=lin_ops(du);loc=list(range(D))
 if a.virtualize:
  from virtual_basis import check
  qo,co,loc=check(k)
 if a.schedule:
  assert a.virtualize;plan=json.loads(a.schedule.read_text());qo=[tuple(x)for x in plan["schedule"]];co=[(y,x)for x,y in qo];loc=plan["row_to_physical"];assert len(qo)==plan["cx"] and sorted(loc)==list(range(D))
  assert all(0<=x<D and 0<=y<D and x!=y for x,y in qo)
 def run_word(x,ops):
  for u,v in ops:x^=((x>>u)&1)<<v
  return x
 def reorder(x):return sum(((x>>i)&1)<<loc[i]for i in range(D))
 for x in range(Q):
  assert run_word(x,qo)==reorder(apply(f,x)) and run_word(x,co)==reorder(apply(du,x))
  assert run_word(run_word(x,qo),reversed(qo))==x and run_word(run_word(x,co),reversed(co))==x
 for i in range(D):
  for j in range(D):assert (run_word(1<<i,qo)&run_word(1<<j,co)).bit_count()%2==int(i==j)
 with a.source.open('rb') as src,mmap.mmap(src.fileno(),0,access=mmap.ACCESS_READ)as m:
  nq,nb,nreg=struct.unpack_from('<3I',m,20);assert nq==native_width;regs={};pos=104
  for _ in range(nreg):
   tag,z=struct.unpack_from('<QQ',m,pos);assert tag==0;rec=m[pos+16:pos+16+z];name,n=struct.unpack_from('<II',rec);assert z==8+name+4*n
   key=rec[8:8+name].decode();vals=struct.unpack_from('<'+'I'*n,rec,8+name);assert key not in regs;regs[key]=vals;pos+=16+z
  assert set(regs)=={f'S{i}'for i in range(N)}|{f'E{i}'for i in range(M)};assert all(len(r)==D for r in regs.values());regend=pos
  qs=[tuple(x&0x7fffffff for x in regs[f'S{i}'])for i in range(N)];bs=[regs[f'E{j}']for j in range(M)]
  assert all(x>>31 for i in range(N)for x in regs[f'S{i}'])and all(not x>>31 for b in bs for x in b);assert len({x for q in qs for x in q})==N*D and len({x for q in bs for x in q})==M*D
  assert max(x for q in qs for x in q)<nq and max(x for b in bs for x in b)<nb
  perm=np.arange(nb,dtype=np.uint32)
  # Raw E_{2^k j} accesses physical E_j after physical inverse-dual transform.
  for j in range(M):perm[list(bs[dest[j]])]=[bs[j][loc[i]]for i in range(D)]
  qperm=np.arange(nq,dtype=np.uint32)
  for q in qs:qperm[list(q)]=[q[loc[i]]for i in range(D)]
  invqperm=np.empty_like(qperm);invqperm[qperm]=np.arange(nq,dtype=np.uint32);assert np.array_equal(qperm[invqperm],np.arange(nq,dtype=np.uint32))
  invperm=np.empty_like(perm);invperm[perm]=np.arange(nb,dtype=np.uint32);assert np.array_equal(perm[invperm],np.arange(nb,dtype=np.uint32))
  qops=[(q[x],q[y])for q in qs for x,y in qo];cops=[(b[x],b[y])for b in bs for x,y in co]
  i32=lambda vals:np.asarray(vals,dtype='<u4').tobytes()
  prefix={1:bytes([33])*len(qops)+bytes([194])*len(cops),5:i32([x for x,y in qops]),6:i32([y for x,y in qops]),8:i32([y for x,y in cops]),9:i32([x for x,y in cops])}
  suffix={1:bytes([194])*len(cops)+bytes([33])*len(qops),5:i32([x for x,y in reversed(qops)]),6:i32([y for x,y in reversed(qops)]),8:i32([y for x,y in reversed(cops)]),9:i32([x for x,y in reversed(cops)])}
  sec={}
  while pos<len(m):
   c,z=struct.unpack_from('<QQ',m,pos);assert c not in sec and pos+16+z<=len(m);sec[c]=(pos+16,z);pos+=16+z
  assert pos==len(m)and set(sec)==set(range(1,12))
  old=list(struct.unpack_from('<9Q',m,32));counts=old[:];counts[0]+=2*(len(qops)+len(cops));counts[2]+=2*len(qops);counts[4]+=2*len(cops);counts[5]+=2*len(cops)
  hdr=bytearray(m[:104]);struct.pack_into('<9Q',hdr,32,*counts);remaps={}
  with a.out.open('xb')as out:
   out.write(hdr);out.write(m[104:regend])
   for c,(off,z)in sorted(sec.items()):
    pfx=prefix.get(c,b'');sfx=suffix.get(c,b'');out.write(struct.pack('<QQ',c,z+len(pfx)+len(sfx)));out.write(pfx);nchange=0
    for st in range(off,off+z,4<<20):
     end=min(st+(4<<20),off+z);d=m[st:end]
     if c in (2,3,4,5,6,7,8,9):
      v=np.frombuffer(d,dtype='<u4');mapping=perm if c in(8,9)else qperm;assert v.max(initial=0)<len(mapping);tmp=mapping[v];nchange+=int(np.count_nonzero(tmp!=v));d=tmp.astype('<u4').tobytes()
     out.write(d)
    out.write(sfx);remaps[c]=nchange
  with a.out.open('rb')as out:
   assert out.read(104)==hdr and out.read(regend-104)==m[104:regend]
   for c,(off,z)in sorted(sec.items()):
    pfx=prefix.get(c,b'');sfx=suffix.get(c,b'');assert struct.unpack('<QQ',out.read(16))==(c,z+len(pfx)+len(sfx));assert out.read(len(pfx))==pfx
    for st in range(off,off+z,4<<20):
     end=min(st+(4<<20),off+z);d=out.read(end-st)
     if c in(2,3,4,5,6,7,8,9):
      mapping=invperm if c in(8,9)else invqperm;d=mapping[np.frombuffer(d,dtype='<u4')].astype('<u4').tobytes()
     assert d==m[st:end]
    assert out.read(len(sfx))==sfx
   assert out.read()==b''
 cert={'source_sha256':ident,'candidate_sha256':sha(a.out),'power':k,'label_multiplier':t,'label_inverse_multiplier':ti,'field_modulus':0x1053,'F_columns':f,'F_inverse_columns':fi,'dual_columns':du,'dual_inverse_columns':dui,'q_word_schedule':qo,'mask_word_schedule':co,'virtual_output_permutation':loc,'virtualized':a.virtualize,'schedule_receipt_sha256':sha(a.schedule)if a.schedule else None,'all4096_schedule_maps_and_inverse':True,'all144_virtual_pairing_basis_checks':True,'qubits':nq,'classical_bits':nb,'source_ops':old[0],'candidate_ops':counts[0],'source_static_T':old[1],'candidate_static_T':counts[1],'prefix_quantum_CX':len(qops),'prefix_classical_XOR':len(cops),'all4096_field_values_and_inverse':True,'all144_pairing_basis_checks':True,'all4095_label_permutation_checks':True,'all_raw_operand_remap_counts':remaps,'register_metadata_exact':True,'all_operand_columns_inverse_readback':True,'scope':'Fixed Frobenius automorphism bridge, exact full native conjugate; different input chart may inherit/redistribute decoder failures. No score or superiority claim pending actual matched verifier.'}
 a.receipt.write_text(json.dumps(cert,indent=2)+'\n');print(json.dumps(cert,indent=2),flush=True)
if __name__=='__main__':main()

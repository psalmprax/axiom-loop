"""Coherent reciprocal chart wrapper around immutable KMB.
Reverse syndrome register pairs and transform classical masks by exact inverse transpose.
Outer transformations are involutions and add zero CCX."""
from pathlib import Path
import numpy as np,sys,json,struct,mmap,array,hashlib
from reciprocal_math import M,A,cols
def sha(p):
 with open(p,"rb")as f:return hashlib.file_digest(f,"sha256").hexdigest()
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'assets/gauge/repository/research/decoder_gauge_r2/root'))
from adaptive_gauge import Emit,sections
def main():
 source,out,rec=map(Path,sys.argv[1:])
 with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as m:
  rend,sec=sections(m);nq,nb=struct.unpack_from('<II',m,20);old=list(struct.unpack_from('<9Q',m,32));assert nq in (900,889)
  assert sha(source) in ('4815ec217a1712a92550b0243dee6f1398ab1fd75004830378b982b2cb68a3d3','66927a3a273f74a9ae43ee24be2f00cc3547c25e9c6b34644fe401d78c192f7b')
  # Validate actual canonical registry, not merely assumed ordering.
  pos=104
  for k in range(70+M):
   tag,n=struct.unpack_from('<QQ',m,pos);assert tag==0
   reg=m[pos+16:pos+16+n];nn,nw=struct.unpack_from('<II',reg);assert nw==12 and n==8+nn+48
   name=reg[8:8+nn].decode();isq=k<70;v=k if isq else k-70;assert name==f'{"S" if isq else "E"}{v}'
   assert list(struct.unpack_from('<12I',reg,n-48))==[a|(0x80000000 if isq else 0)for a in range(12*v,12*v+12)]
   pos+=16+n
  # The registered mask mapping is validated independently by official validate_registers in native replay.
  e=Emit();tmp=list(range(nb,nb+12));e.clear(tmp)
  # Transpose columns as coefficient-of-source-bit -> output parity.
  def transform(j,src,dst):
   e.clear(dst)
   for i in range(12):
    for k in range(12):
     if (int(cols[j,k])>>i)&1:e.xor(dst[k],src[i])
  for j in range(1,(M+1)//2):
   jj=M-j;x=list(range(12*j,12*(j+1)));y=list(range(12*jj,12*(jj+1)))
   e.copy(x,tmp);transform(jj,y,x);transform(j,tmp,y)
  e.clear(tmp)
  sw0=array.array('I');sw1=array.array('I');swop=array.array('B')
  for k in range(35):
   for j in range(12):
    sw0.append(12*k+j);sw1.append(12*(69-k)+j);swop.append(34)
  after={1:e.op.tobytes()+swop.tobytes(),5:sw0.tobytes(),6:sw1.tobytes(),8:e.b.tobytes(),9:e.c.tobytes()}
  # No phase effects during coordinate change, same involution at both endpoints.
  delta=[len(after[1]),0,len(sw0),0,len(e.b),len(e.c),0,0,0];new=[a+2*b for a,b in zip(old,delta)]
  assert new[1]==old[1]
  hd=bytearray(m[:104]);struct.pack_into('<I',hd,24,nb+12);struct.pack_into('<9Q',hd,32,*new)
  with out.open('wb')as fo:
   fo.write(hd);fo.write(m[104:rend])
   for k,(off,n)in sorted(sec.items()):
    x=after.get(k,b'');fo.write(struct.pack('<QQ',k,n+2*len(x)));fo.write(x)
    for i in range(off,off+n,4<<20):fo.write(m[i:min(i+(4<<20),off+n)])
    fo.write(x)
  with out.open('rb')as fo,mmap.mmap(fo.fileno(),0,access=mmap.ACCESS_READ)as cm:
   re,ss=sections(cm);assert re==rend and cm[:104]==hd and cm[104:rend]==m[104:rend]
   for k,(off,n)in sorted(sec.items()):
    x=after.get(k,b'');no,nn=ss[k];assert nn==n+2*len(x) and cm[no:no+len(x)]==x and cm[no+len(x)+n:no+nn]==x
    for i in range(0,n,4<<20):s=min(4<<20,n-i);assert cm[no+len(x)+i:no+len(x)+i+s]==m[off+i:off+i+s]
 rec.write_text(json.dumps({'source_sha256':sha(source),'candidate_sha256':sha(out),'width':nq,'old_bits':nb,'new_bits':nb+12,'source_ops':old[0],'candidate_ops':new[0],'static_T_like':new[1],'byte_exact_retained':True,'scope':'unconditional reciprocal chart: signed support/mask transform; fixed chart not claimed universal superiority'},indent=2))
if __name__=='__main__':main()

import struct,sys,random,json
from pathlib import Path
from axiom_gtc.r41_series_transcript import Field
def main():
 p=Path(sys.argv[1]);out=Path(sys.argv[2]);f=Field(12);rng=random.Random(4545)
 with p.open('rb') as a:
  h=a.read(104);nq,nb,nr=struct.unpack_from('<III',h,20);regs={}
  for _ in range(nr):
   k,n=struct.unpack('<QQ',a.read(16));assert k==0;d=a.read(n);s,v=struct.unpack_from('<II',d);name=d[8:8+s].decode();regs[name]=struct.unpack_from('<'+'I'*v,d,8+s)
 q=[0]*nq;b=[0]*nb;expect=0;rows=[]
 for lane in range(64):
  w=(0,1,2,5,10,20,30,31,32,33,34,35)[lane%12] if lane<24 else 27+rng.randrange(9)
  js=rng.sample(range(4095),w);es=[rng.randrange(1,4096) for _ in js];m=[rng.randrange(4096) for _ in range(4095)]
  sy=[0]*70
  for j,e in zip(js,es):
   for i in range(70):sy[i]^=f.mul(e,f.power(f.primitive,(i+1)*j))
  for i,s in enumerate(sy):
   for k,x in enumerate(regs['S'+str(i)]):q[x&0x7fffffff]|=((s>>k)&1)<<lane
  for j,s in enumerate(m):
   for k,x in enumerate(regs['E'+str(j)]):b[x]|=((s>>k)&1)<<lane
  expect|=(sum((e&m[j]).bit_count() for j,e in zip(js,es))%2)<<lane;rows.append(w)
 out.write_bytes(struct.pack('<'+'Q'*(len(q)+len(b)+1),*q,*b,expect));print(json.dumps(dict(weights=rows,expected_phase=expect)))
if __name__=='__main__':main()

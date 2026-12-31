"""Exact dirty ANF proof of the pinned endpoint B inverse-leading invariant."""
from pathlib import Path
import hashlib,sys,ast,re,json
A=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
pins={'contest/contest/kickmix/kickmix.so':'c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e','components/trillion2-native/endpoint-borrowed32-forward.kmb':'7f9cd2f4eb130322da63b83e538c23ebbb70c2ecbe1c6aa19a97feaae60f76c5'}
for path,h in pins.items():
 with (A/path).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
sys.path.insert(0,str(A/'contest/contest/kickmix'));import kickmix as km
import tempfile
with tempfile.TemporaryDirectory() as t:
 p=Path(t)/'endpoint.kmx';km.Circuit.from_file(str(A/'components/trillion2-native/endpoint-borrowed32-forward.kmb'),format='kmb').to_file(str(p))
 ls=[x for x in p.read_text().splitlines()if not x.startswith(('APPEND','REGISTER'))]
def wires(l):return tuple(map(int,re.findall(r'\bq(\d+)\b',l)))
groups=[];last=None
for i,l in enumerate(ls):
 h={x//24 for x in wires(l) if x<768}
 assert len(h)<=1
 if not h:continue
 h=h.pop()
 if h!=last:groups.append((i,h));last=h
assert [j for i,j in groups]==list(range(32))*2
start=groups[0][0]
n=list(range(792,804));d=list(range(768,780));e=list(range(804,816))
prefix=[(i,l)for i,l in enumerate(ls[:start])if set(wires(l))&set(n+d)]
assert sum(l=='X q768' for i,l in prefix)==1
assert all(l=='X q768' or (l.startswith('CX ')and wires(l)[0] in n and wires(l)[1] in e)for i,l in prefix)
def gf(a,b):
 z=0
 while b:
  if b&1:z^=a
  b>>=1;a<<=1
  if a&4096:a^=0x1053
 return z
def mul_anf(a,b):
 c=set()
 for x in a:
  for y in b:
   v=x|y
   if v in c:c.remove(v)
   else:c.add(v)
 return c
rows=[]
for j in range(32):
 lo=groups[j][0];hi=groups[j+1][0]
 head=list(range(24*j,24*j+24));p1=head[:12]
 qset=set(n+d+e+head);assert all(set(wires(l))<=qset for l in ls[lo:hi])
 state={q:{1<<q}for q in qset}
 for l in ls[lo:hi]:
  a=l.split()[0];q=wires(l)
  if a=='X':state[q[0]]^={0}
  elif a=='CX':state[q[1]]^=state[q[0]]
  elif a=='CCX':state[q[2]]^=mul_anf(state[q[0]],state[q[1]])
  elif a=='SWAP':state[q[0]],state[q[1]]=state[q[1]],state[q[0]]
  else:raise ValueError(l)
 assert all(state[q]=={1<<q}for q in head+n)
 # D old slot becomes Nnew=d + p1*n.
 for k,q in enumerate(d):
  node=([0]+[k for k in range(1,17)for _ in range(2)])[j]
  c=2048^gf(2*node,2*node)^(2*node)
  inv=next(y for y in range(1,4096)if gf(c,y)==1)
  exp={1<<qq for i,qq in enumerate(d)if gf(inv,1<<i)>>k&1}
  for i,t in enumerate(p1):
   for j2,v in enumerate(n):
    if gf(inv,gf(1<<i,1<<j2))>>k&1:exp.add((1<<t)|(1<<v))
  assert state[q]==exp,(j,k,len(state[q]),len(exp))
 rows.append(dict(head=j,start=lo,stop=hi,instructions=hi-lo,head_and_nd_checks=48,passed=True))
 n,d=d,n
assert n==list(range(792,804))and d==list(range(768,780))
r=dict(passed=True,scope='exact arbitrary-dirty bit-level ANF of 32 native zero endpoint transforms; n,d independent of e and all head inputs restored',artifact_pins=pins,steps=32,bit_checks=1536,rows=rows,invariant='after P32 zero borrowed d starts one, each forward (n,d)->((d+p_i0*n)/c_i,n), with u0=d32/n32 when n32 !=0; inverse zero endpoint recurrence on (1,u0) gives 1/n32',full_decoder=False)
out.write_text(json.dumps(r,indent=2)+'\n');print(r)

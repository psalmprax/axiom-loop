"""One-hole exact nonlinear chart for a complete local peak window."""
from pathlib import Path
import numpy as np,mmap,struct,hashlib,sys,json
P=Path(__file__).parent
A=P.parent/"assets"
source=A/"r39plus.kmb"
assert hashlib.file_digest(source.open("rb"),"sha256").hexdigest()=="b39c833126cf8720670580f1174e474476265211b7b06cf83c9224a687817d09"
kit=A/"contest/kickmix/kickmix.so"
assert hashlib.file_digest(kit.open("rb"),"sha256").hexdigest()=="c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"
sys.path.insert(0,str(kit.parent))
import kickmix as km
def read(lo,hi):
 with source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
  pos=104
  for _ in range(struct.unpack_from('<I',mm,28)[0]):pos+=16+struct.unpack_from('<Q',mm,pos+8)[0]
  sec={}
  while pos<len(mm):
   k,n=struct.unpack_from('<QQ',mm,pos);pos+=16;sec[k]=(pos,n);pos+=n
  def arr(k):o,n=sec[k];return np.frombuffer(mm,dtype='u1' if k==1 else '<u4',offset=o,count=n//(1 if k==1 else 4))
  op=arr(1);m=op[:lo];ix={k:int(np.count_nonzero(m&48==bits)) for k,bits in [(2,48),(3,48),(4,48),(5,32),(6,32),(7,16)]};ix[8]=int(np.count_nonzero(m&64));ix[9]=int(np.count_nonzero(m&128))
  ar={k:arr(k) for k in range(2,10)};out=[]
  for i in range(lo,hi):
   o=int(op[i]);base=o&127
   kq={16:[7],32:[5,6],48:[2,3,4],0:[]}[o&48];kv=kq+([8] if o&64 else [])+([9] if o&128 else [])
   vals=[]
   for k in kv:vals.append(int(ar[k][ix[k]]));ix[k]+=1
   out.append((o,tuple(vals)))
  del ar,op,m
 return out
def var(q):return {frozenset([q])}
ONE={frozenset()}
def mul(a,b):
 out=set()
 for x in a:
  for y in b:out^={x|y}
 return out
def dep(p,q):return any(q in m for m in p)
def subst(p,q,r):
 out=set()
 for m in p:
  if q in m:out^=mul({m-{q}},r)
  else:out^={m}
 return out
def factor_quadratic(poly):
    """Exact symplectic elimination of a Boolean quadratic polynomial."""
    p=set(poly);factors=[]
    while True:
        edge=next(iter(sorted((m for m in p if len(m)==2),key=lambda m:sorted(m))),None)
        if edge is None:break
        a,b=sorted(edge)
        A={next(iter(m-{a})) for m in p if len(m)==2 and a in m and b not in m}
        B={next(iter(m-{b})) for m in p if len(m)==2 and b in m and a not in m}
        L={a}|B;R={b}|A
        product=mul({frozenset([x]) for x in L},{frozenset([x]) for x in R})
        p^=product
        factors.append((a,b,L-{a},R-{b}))
    # Independent reconstruction of the ANF; no dropped diagonal terms.
    reconstructed=set(p)
    for a,b,A,B in factors:
        reconstructed^=mul({frozenset([x]) for x in ({a}|A)},{frozenset([x]) for x in ({b}|B)})
    if reconstructed!=poly:raise ArithmeticError("quadratic factor reconstruction")
    return factors,p


def gates(p,t=None):
 out=[]
 if t is not None:
  if any(t in m or len(m)>2 for m in p):raise ValueError("unsupported target polynomial")
  factors,p=factor_quadratic(p)
  for a,b,A,B in factors:
   pre=[f"CX q{x} q{a}" for x in sorted(A)]+[f"CX q{x} q{b}" for x in sorted(B)]
   out+=pre+[f"CCX q{a} q{b} q{t}"]+list(reversed(pre))
 for m in sorted(p,key=lambda v:(len(v),sorted(v))):
  v=sorted(m)
  if t is None:
   if not 1<=len(v)<=3:raise ValueError("unsupported phase degree")
   out.append(("Z","CZ","CCZ")[len(v)-1]+" "+" ".join(f"q{x}" for x in v))
  else:
   if t in v or len(v)>2:raise ValueError("unsupported target polynomial")
   out.append(("X","CX","CCX")[len(v)]+" "+" ".join(f"q{x}" for x in v+[t]))
 return out
def text(o,q):
 base=o&127
 if o&128 or base in (1,3):raise ValueError("guard unsupported")
 if base==80:return f"HMR q{q[0]} b{q[1]}"
 return {16:"Z",17:"X",32:"CZ",33:"CX",34:"SWAP",48:"CCZ",49:"CCX",50:"CSWAP"}[base]+" "+" ".join(f"q{x}" for x in q)
def compile_peak(ops,h,freed):
 p=set(); out=[];old=[];peak=0;maxdeg=0;writes=0;expanded=0
 for o,q in ops:
  line=text(o,q);old.append(line);base=o&127
  if base==80:
   if q[0]==h or dep(p,q[0]):raise ValueError("measurement consumes required chart variable")
   out.append(line);continue
  if base in (17,33,49):
   t=q[-1]; c=ONE
   for x in q[:-1]:c=mul(c,p if x==h else var(x))
   if t==h:p^=c;writes+=1
   elif h in q[:-1]:
    if dep(p,t):raise ValueError("virtual control depends on target")
    out+=gates(c,t);expanded+=1
   else:
    out.append(line)
    p=subst(p,t,var(t)^c)
  elif base in (16,32,48):
   if h in q:
    c=ONE
    for x in q:c=mul(c,p if x==h else var(x))
    out+=gates(c);expanded+=1
   else:out.append(line)
  elif base==34:
   if h in q:raise ValueError("swap involving hole unsupported")
   a,b=q
   p={frozenset(b if v==a else a if v==b else v for v in m) for m in p};out.append(line)
  else:raise ValueError("unsupported operation")
  if len(p)>128 or max(map(len,p),default=0)>4:raise ValueError("chart expression budget")
  peak=max(peak,len(p));maxdeg=max(maxdeg,max(map(len,p),default=0))
 if dep(p,freed):raise ValueError("freed qubit referenced")
 out+=gates(p,freed)
 return old,out,{"peak_terms":peak,"max_degree":maxdeg,"eliminated_target_updates":writes,"expanded_control_uses":expanded,"final_polynomial":[sorted(m) for m in sorted(p,key=lambda v:(len(v),sorted(v)))]}
def verify(lo,hi,h,freed,label="first-peak"):
 ops=read(lo,hi+1);old,new,stats=compile_peak(ops,h,freed)
 circuits=[km.Circuit("\n".join(x)+"\n") for x in [old,new]]
 # fresh arbitrary dirty input on every touched physical wire except initial hole
 touched=sorted({x for o,q in ops for x in (q[:1] if o==80 else q)})
 if h not in touched:raise ValueError("hole not used")
 kept=[q for q in touched if q!=h]
 assert max(kept)<900
 rng=np.random.default_rng(116716)
 rows=[]
 for seed in (851,852):
  grid=rng.integers(0,2,size=(len(kept),2048),dtype=np.uint8).astype(bool)
  vals=[]
  for j,c in enumerate(circuits):
   sim=km.Simulator(batch_size=2048,seed=seed,debug_print=False,counting_operations=True);sim.use_same_registers_as(c)
   sim.write_across_shots(km.array([km.q(q) for q in kept]),grid);sim.do(c)
   logical=[q for q in kept if q!=freed]
   read_wires=logical+([h,freed] if j==0 else [freed])
   v=sim.read_across_shots(km.array([km.q(q) for q in read_wires]))
   if j==1:v=np.concatenate([v,np.zeros((1,2048),dtype=bool)])
   vals.append((v,sim.read_phase_flipped_across_shots(),sim.operation_statistics().num_toffoli_like))
  assert np.array_equal(vals[0][0],vals[1][0]) and np.array_equal(vals[0][1],vals[1][1])
  rows.append({"seed":seed,"shots":2048,"old_active_T":int(vals[0][2]),"new_active_T":int(vals[1][2]),"equal_values_and_phase":True})
 for name,c in zip(("original","virtual"),circuits):c.to_file(str(P/f"{label}-{name}.kmb"),format="kmb")
 result={"source_indices":[lo,hi],"omitted_wire":h,"freed_wire":freed,"scope":"actual local peak window, omitted input initially zero and physical hole passes to HMR reset wire at exit; not complete decoder","old_operations":len(old),"new_operations":len(new),"old_static_T":int(circuits[0].operation_statistics().num_toffoli_like),"new_static_T":int(circuits[1].operation_statistics().num_toffoli_like),"stats":stats,"native":rows}
 (P/f"{label}-result.json").write_text(json.dumps(result,sort_keys=True,indent=2));print(json.dumps(result))
if __name__=="__main__":verify(110493811,110493907,899,885)

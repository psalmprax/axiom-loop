"""Independent exact local transition proof in cyclotomic polynomial coordinates.
No MPS ring arithmetic imported; compare local basis amplitudes and transfers.
"""
from pathlib import Path
import sys,json,hashlib,itertools
P=Path(__file__).parent;sys.path.insert(0,str(P.parent));from dense_oracle import add,minus,prod,star,phase,Z,I

def poly(x):a,b,c,d=x;return (a,b+d,c,d-b)
def sc(a,k):return tuple(x*k for x in a)
def total(xs):
 z=Z
 for x in xs:z=add(z,x)
 return z
def pw(x,n):
 z=I
 for _ in range(n):z=prod(z,x)
 return z
def align(a,e,b,f):return sc(a,1<<max(0,f-e))==sc(b,1<<max(0,e-f))
def read_tables():
 it=iter((P/'tables.txt').read_text().splitlines());out={}
 for h in it:
  name,n=h.split();out[name]=[list(map(int,next(it).split()))for _ in range(int(n))]
 return out

def run():
 bank=json.loads((P/'template-bank.json').read_text());tb=read_tables();T=bank['tensors'];E=[list(map(poly,v))for v in bank['environments']];V=[list(map(poly,v))for v in bank['amp_vectors']]
 def entry(t,l,s,r):return poly(t['entries'][l][s][r])
 def contract(ts,l,bits,r):
  v=[I if i==l else Z for i in range(ts[0]['dl'])]
  for t,b in zip(ts,bits):v=[total(prod(v[i],entry(t,i,b,j))for i in range(t['dl']))for j in range(t['dr'])]
  return v[r]
 checks=0
 for op,a,b,c,x,y,z in tb['G']:
  raw=[T[i]for i in (a,b,c)if i>=0];new=[T[i]for i in (x,y,z)if i>=0];er=sum(t['e']for t in raw);en=sum(t['e']for t in new);n=len(raw)
  assert raw[0]['dl']==new[0]['dl'] and raw[-1]['dr']==new[-1]['dr']
  for l in range(raw[0]['dl']):
   for r in range(raw[-1]['dr']):
    for bits in itertools.product((0,1),repeat=n):
     actual=contract(new,l,bits,r);q=list(bits)
     if op==0:
      expect=prod((0,1,0,-1),add(contract(raw,l,(0,),r),sc(contract(raw,l,(1,),r),-1 if bits[0]else 1)));ex=er+1
     elif op==1:expect=phase(contract(raw,l,bits,r),bits[0]);ex=er
     elif op==2:expect=sc(contract(raw,l,bits,r),-1 if all(bits)else 1);ex=er
     else:
      if q[0]and q[1]:q[2]^=1
      expect=contract(raw,l,q,r);ex=er
     assert align(actual,en,expect,ex),(op,a,b,c,bits);checks+=1
 def transfer(tid,eid,side,s):
  t=T[tid];dl,dr=t['dl'],t['dr'];e=E[eid];z=[Z]*((dr*dr)if side=='L'else(dl*dl))
  for b in (range(2)if s==-1 else(s,)):
   for l,m,r,q in itertools.product(range(dl),range(dl),range(dr),range(dr)):
    v=prod(entry(t,l,b,r),star(entry(t,m,b,q)));i,j=(r*dr+q,l*dl+m)if side=='L'else(l*dl+m,r*dr+q);z[i]=add(z[i],prod(v,e[j]))
  return z
 transfers=0
 for tid,eid,out,g in tb['R']:
  raw=transfer(tid,eid,'R',-1);assert raw==[sc(x,g)for x in E[out]];transfers+=len(raw)
 for tid,eid,s,out,*factor in tb['L']:
  raw=transfer(tid,eid,'L',s);assert raw==[prod(x,poly(factor))for x in E[out]];transfers+=len(raw)
 weights=0
 for tid,l,r,l0,l1,a,b,c,d in tb['W']:
  for s,out,w in ((0,l0,(a,b,0,0)),(1,l1,(c,d,0,0))):
   raw=transfer(tid,l,'L',s);v=total(prod(x,y)for x,y in zip(raw,E[r]));assert v==poly(w);weights+=1
 cuts=0
 for l,r,expected in tb['C']:
  d=math_isqrt(len(E[l]));M=[[total(prod(E[l][i*d+k],E[r][j*d+k])for k in range(d))for j in range(d)]for i in range(d)];actual=any(prod(M[i][p],M[j][q])!=prod(M[i][q],M[j][p])for i in range(d)for j in range(i+1,d)for p in range(d)for q in range(p+1,d));assert actual==bool(expected);cuts+=1
 amps=0
 for tid,vid,bit,out,m,k,f in tb['A']:
  t=T[tid];raw=[total(prod(V[vid][i],entry(t,i,bit,j))for i in range(t['dl']))for j in range(t['dr'])];fact=prod(phase(pw((0,1,0,-1),m),k),pw(poly((1,1,1,0)),f));assert raw==[prod(x,fact)for x in V[out]];amps+=len(raw)
 out=dict(passed=True,gate_local_basis_checks=checks,transfer_entries_checked=transfers,weight_entries_checked=weights,cut_witnesses_checked=cuts,amplitude_entries_checked=amps,scope='Independent exact dense cyclotomic polynomial arithmetic verifies every precompiled local transition, no MPS ring operations reused.')
 (P/'independent-tables.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':'))+'\n');print(out)
def math_isqrt(x):return int(x**.5)
if __name__=='__main__':run()

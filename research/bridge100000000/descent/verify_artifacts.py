"""Validate complete block/status ledger and independently check all retained sample semantics.
C++ executed every input; this audit replays sample direct matrix constraints in Python,
not claiming a third full 16M run.
"""
from pathlib import Path
from collections import Counter
from itertools import combinations
import hashlib,json,struct
R=Path(__file__).parent
T=[(0,0),(1,2),(2,1),(1,3),(1,1),(1,0),(0,1)]
def n(t):f,s=T[t];return 2*f+s
def N(t):f,s=T[t];d=n(t);return sum(1<<((f+i)*d+i)for i in range(f))
def row(A,i,c):return A>>(i*c)&((1<<c)-1)
def app(A,r,c,x):return sum(((row(A,i,c)&x).bit_count()%2)<<i for i in range(r))
def identity(z):return sum(1<<(i*z+i)for i in range(z))
def lin(a,b,A):return all(app(A,n(b),n(a),app(N(a),n(a),n(a),1<<j))==app(N(b),n(b),n(b),app(A,n(b),n(a),1<<j))for j in range(n(a)))
def rank(xs):
 p={}
 for x in xs:
  while x:
   i=x.bit_length()-1
   if i in p:x^=p[i]
   else:p[i]=x;break
 return len(p)
def null(xs,d):
 # Brute small elimination with independent low pivot rank and free columns.
 A=list(xs);k=0;piv=[]
 for j in range(d):
  p=next((i for i in range(k,len(A))if A[i]>>j&1),None)
  if p is None:continue
  A[k],A[p]=A[p],A[k];
  for i in range(len(A)):
   if i!=k and A[i]>>j&1:A[i]^=A[k]
  piv.append(j);k+=1
  if k==len(A):break
 out=[]
 for j in range(d):
  if j not in piv:out.append((1<<j)^sum((A[i]>>j&1)<<v for i,v in enumerate(piv)))
 return out

def site(s):
 ty=s['types'];V=[i for i,t in enumerate(ty)if t>=0];off={};d=0
 for v in V:off[v]=d;d+=n(ty[v])
 E=s['edges'];M={};r=[];valid=True;rev=True;linear=True;types=True;invert=True
 for u,v,A,B in E:
  a,b=ty[u],ty[v];x,y=n(a),n(b);M[u,v]=A;M[v,u]=B;types&=a==b;linear&=lin(a,b,A)and lin(b,a,B)
  invert&=x==y and len({app(A,y,x,z)for z in range(1<<x)})==1<<x and len({app(B,x,y,z)for z in range(1<<y)})==1<<y
  rev&=all(app(B,x,y,app(A,y,x,1<<i))==1<<i for i in range(x))and all(app(A,y,x,app(B,x,y,1<<i))==1<<i for i in range(y))
  for i in range(y):r.append((1<<(off[v]+i))^(row(A,i,x)<<off[u]))
  for i in range(x):r.append((1<<(off[u]+i))^(row(B,i,y)<<off[v]))
 tri=True;nt=0
 for u,v,w in combinations(V,3):
  if (u,v)in M and(v,w)in M and(u,w)in M:
   nt+=1;tri&=all(app(M[v,w],n(ty[w]),n(ty[v]),app(M[u,v],n(ty[v]),n(ty[u]),1<<j))==app(M[u,w],n(ty[w]),n(ty[u]),1<<j)for j in range(n(ty[u])))
 valid=types and linear and invert and rev and tri
 res={'covered':bool(V),'complete':len(E)==len(V)*(len(V)-1)//2,'type':bool(types),'linear':bool(linear),'invert':bool(invert),'rev':bool(rev),'triangle':bool(tri),'valid':bool(valid),'triangles':nt}
 if not valid:return res
 W=null(r,d);Nimages=[];projs=[]
 for z in W:Nimages.append(sum(app(N(ty[v]),n(ty[v]),n(ty[v]),z>>off[v]&((1<<n(ty[v]))-1))<<off[v]for v in V))
 for v in V:projs.append(rank([z>>off[v]&((1<<n(ty[v]))-1)for z in W]))
 f=rank(Nimages);res.update(dim=len(W),fr=f,tor=len(W)-2*f,effective=all(x==len(W)==n(ty[v])for x,v in zip(projs,V)))
 return res

def enc(s):
 b=bytearray([len(s['types'])])+bytearray(t+1 for t in s['types'])+bytearray([len(s['edges'])])
 for u,v,A,B in s['edges']:b.extend(struct.pack('<BBII',u,v,A,B))
 return b

def verify_sample(z):
 x=z['input'];s=x['sites'];b=bytearray([2,int(x['morphism'])]);results=[]
 for i,u in enumerate(s):
  b.extend(enc(u));results.append(site(u))
  if x['morphism']:
   b.extend(enc(x['target'][i]));b.extend(b''.join(struct.pack('<I',x['maps'][i][v])for v,t in enumerate(u['types'])if t>=0));assert site(x['target'][i])['effective']
 assert b.hex()==z['input_hex']
 out=bytes.fromhex(z['receipt_hex']);assert out[0]==z['status'];fields=['covered','complete','type','linear','invert','rev','triangle','valid','triangles','comp','dim','fr','tor','effective','exists']
 for i,res in enumerate(results):
  q=dict(zip(fields,out[1+33*i:16+33*i]));assert all(v==q[k]for k,v in res.items()),(z['id'],res,q)
 if x['morphism']:
  linear=True;compatible=True
  for i,u in enumerate(s):
   t=x['target'][i];M=x['maps'][i];edges={(a,b):(A,B)for a,b,A,B in t['edges']}
   for v,c in enumerate(u['types']):
    if c>=0:linear &= lin(c,t['types'][v],M[v])
   for a,b,A,Ai in u['edges']:
    B,Bi=edges[a,b]
    for i0,j0,P,Q in((a,b,A,B),(b,a,Ai,Bi)):
     for k in range(n(u['types'][i0])):
      compatible &= app(M[j0],n(t['types'][j0]),n(u['types'][j0]),app(P,n(u['types'][j0]),n(u['types'][i0]),1<<k))==app(Q,n(t['types'][j0]),n(t['types'][i0]),app(M[i0],n(t['types'][i0]),n(u['types'][i0]),1<<k))
  assert (linear,compatible)==(bool(out[67]),bool(out[68]));expected=0 if linear and compatible else 1
 else:expected=1 if not all(r['valid']for r in results)else 0 if all(r['covered']and r['effective']for r in results)else 2
 assert expected==z['status'];return results

summary=json.loads((R/'summary.json').read_text());assert summary['actual_cases']==16000000 and summary['aggregate']['failed']==0
agg=Counter();hashes=set();samples=[];h=hashlib.sha256()
for f in range(16):
 raw=(R/f'status-{f}.bin').read_bytes();assert len(raw)==250000;h.update(raw)
 lines=[json.loads(l)for l in (R/f'blocks-{f}.jsonl').read_text().splitlines()];assert len(lines)==100
 for i,b in enumerate(lines):
  assert b['family']==f and b['i']==i and b['first_id']==32000000+f*10**6+i*10**4 and b['actual_cases']==10000
  assert len(b['input_sha256'])==len(b['receipt_sha256'])==64;assert b['input_sha256']not in hashes;hashes.add(b['input_sha256'])
  c=Counter((x>>(k*2))&3 for x in raw[2500*i:2500*(i+1)]for k in range(4));a=b['metrics'];assert [c[k]for k in range(4)]==[a['pass'],a['refused'],a['counterexample'],a['failed']];agg.update(c)
 for l in (R/f'samples-{f}.jsonl').read_text().splitlines():
  q=json.loads(l);j=q['id']-(32000000+f*10**6);assert 0<=j<10**6;assert (raw[j//4]>>(2*(j%4)))&3==q['status'];samples.append({'id':q['id'],'status':q['status'],'independent_python_direct':verify_sample(q)})
assert [agg[k]for k in range(4)]==[summary['aggregate'][k]for k in('pass','refused','counterexample','failed')]
out={'actual_status_codes_verified':sum(agg.values()),'block_count':len(hashes),'all_block_status_counts_match':True,'exact_id_interval':[32000000,47999999],'packed_combined_status_sha256':h.hexdigest(),'status_counts':{k:agg[i]for i,k in enumerate(('pass','refused','counterexample','failed'))},'independent_python_samples':len(samples),'sample_checks':samples,'scope':'Ledger and independent Python sample audit; full candidate/direct-oracle execution in C++ separately'}
(R/'integrity.json').write_text(json.dumps(out,indent=2)+'\n');print({k:v for k,v in out.items()if k!='sample_checks'})

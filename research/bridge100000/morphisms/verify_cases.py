"""Third method: virtual-line multiplicities, binomial products in Z[ε,w], local principal parts.
No imports from engine or Newton oracle. Replay serialized admissions and tensor coefficients directly.
"""
from pathlib import Path
from collections import Counter
import json,time,hashlib
H=Path(__file__).parent
def binom(n,k):
 a=1
 for j in range(1,k+1):a=a*(n-j+1)//j
 return a
def pprod(a,b):
 z={}
 for (i,p),x in a.items():
  for (j,q),y in b.items():
   if i+j<4:z[i+j,p+q]=z.get((i+j,p+q),0)+x*y
 return {k:x for k,x in z.items() if x}
def local(f,c,d,e):
 # Solve the triangular 4x4 linear system by substitution. virtual line multiplicities.
 n=[f-c+d-e,c-2*d+3*e,d-3*e,e]
 a={(0,0):1}
 for j,m in enumerate(n):
  b={(k,1):binom(j,k) for k in range(1,4) if binom(j,k)};powers={(0,0):1};s=dict(powers)
  for k in range(1,4):
   powers=pprod(powers,b)
   for ij,v in powers.items():s[ij]=s.get(ij,0)+binom(m,k)*v
  a=pprod(a,s)
 # w=1-(1+z)^(-1); local denominator powers. Multiplying by (1+z)^f.
 h={}
 for (i,p),v in a.items():
  for q in range(p+1):h[i,f-q]=h.get((i,f-q),0)+v*binom(p,q)*(-1)**q
 return all(not v or power>=0 for (_,power),v in h.items()),sum(1 for v in h.values() if v)
def check(c):
 roots=c['roots'];r=Counter(roots);a={u:(x,y,z) for u,x,y,z in c['coeff']};terms=0;ok=True
 for u in r.keys()|a.keys():
  test,n=local(r[u],*a.get(u,(0,0,0)));terms+=n;ok &=test
 ok &= len(roots)<=c['rank']
 if c['kind']!='poly':ok &= len(roots)==c['rank']
 if c['kind']=='su':ok &= sum(roots)==0 and sum(v[0] for v in a.values())==0
 return bool(ok),terms
def product(A,B):
 r=Counter(u+v for u in A['roots'] for v in B['roots']);p={}
 def els(c):
  r=Counter(c['roots']);a={u:v for u,*v in c['coeff']}
  return {u:[r[u],*a.get(u,[0,0,0])] for u in r.keys()|a.keys()}
 for u,a in els(A).items():
  for v,b in els(B).items():
   h=p.setdefault(u+v,[0]*4)
   for j,x in enumerate(a):
    for k,y in enumerate(b[:4-j]):h[j+k]+=x*y
 C={'roots':sorted(r.elements()),'coeff':[[u,*v[1:]] for u,v in sorted(p.items()) if any(v[1:])],
    'rank':A['rank']*B['rank'],'kind':'su' if A['kind']==B['kind']=='su' else 'gl' if all(c['kind']!='poly' for c in (A,B)) else 'poly'}
 assert all(r[u]==p[u][0] for u in r.keys()|p.keys())
 return C
def main():
 t=time.monotonic();raw=(H/'cases.json').read_bytes();records=json.loads(raw);ids=set();inputs=set();terms=chars=products=0
 for i in records:
  assert i['id'] not in ids;ids.add(i['id']);c=i['input'];k=json.dumps(c,sort_keys=True);assert k not in inputs;inputs.add(k)
  if i['family']=='tensor':
   A,B=c['first'],c['second'];C=product(A,B);assert C==i['product'];products+=1
   aa,ta=check(A);bb,tb=check(B);cc,tc=check(C);terms+=ta+tb+tc;chars+=3
   assert [aa,bb]==i['factor_admission'] and cc==i['product_admission'] and i['status']==('pass' if aa and bb else 'counterexample' if cc else 'refused')
  else:
   ok,n=check(c);chars+=1;terms+=n;assert ok==(i['status']=='pass');assert i['status'] in ('pass','refused','counterexample')
 assert ids==set(range(16000,32000))
 out={'ids':[16000,31999],'unique_inputs':len(inputs),'characters':chars,'independent_virtual_line_principal_coefficients':terms,
      'tensor_products':products,'case_sha256':hashlib.sha256(raw).hexdigest(),'errors':0,'seconds':time.monotonic()-t}
 (H/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()

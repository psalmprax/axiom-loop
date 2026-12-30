"""Exactly 1600 deterministic mathematical grids, IDs1600..3199."""
import json,hashlib,collections,math,time
from pathlib import Path
from engine import *
H=Path(__file__).parent
FAMILIES=[(s,F(1,2**s),'Z','special')for s in (1,2,4)]+[(s,F(0),'Z','diagonal-adams-only')for s in (1,2,3,4)]+[(s,F(0) if s%2 else F(1,2**s),'Z[1/2]','special')for s in (1,2,3,4,5)]
SPECIAL=[(1,F(1,2),'Z','special'),(2,F(1,4),'Z','special'),(4,F(1,16),'Z','special'),(3,F(0),'Z[1/2]','special')]

def unique(xs):return list(dict.fromkeys(xs))
def rec(i,c,family):
 c=dict(c);c['family']=family;ok,why=classify(c);audit=verify_series(c);assert ok==audit['admitted'],(i,c,ok,why,audit)
 status='pass' if ok else 'counterexample' if family=='diagonal-newton' and why.startswith('integral Newton') else 'refused'
 # A first-order admitted tangent with insufficient second-order multiplicity may force an h coefficient outside D.
 s=c['weight'];C0=F(c['C']);g=dec(c['g']);m=Counter(c['roots']);ob=[{'exponent':u,'forced_h':str(kappa(s)*v*v-C0*v)} for u,v in g.items() if m[u]>=s and m[u]<2*s and not coeff_ok(kappa(s)*v*v-C0*v,c['ring'])]
 return {'id':i,'input':c,'family':family,'status':status,'admission_reason':why,'independent':audit,'forced_integral_second_order_lift_obstruction':ob}
def rank_grid():
 for s,C0,D,mode in FAMILIES:
  ms=unique([0,s,max(s+1,2*s-1),2*s+1,3*s+1]);assert len(ms)==5
  cs=[F(0),F(1),F(2),F(3)] if D=='Z' else [F(0),F(1,2),F(1),F(-2)]
  for m in ms:
   for c in cs:
    tuned=kappa(s)*c*c-C0*c;hs=unique([F(0),F(1),tuned,tuned+1,F(-1),F(2)])[:4];assert len(hs)==4
    for h in hs:
     roots=[1]*m+[-1]*(2*s);g={1:c,-1:F(1) if c in (F(2),F(-2)) else F(0)};hp={1:h};n=len(roots)+(m%2)
     yield inp(roots,g,hp,s,C0,n,'poly',D,mode)
def determinant_grid():
 for s,C0,D,mode in SPECIAL:
  for kind in ('gl','su'):
   for m in (s,2*s,2*s+1):
    for c in (-2,-1,0,1,2):
     for adverse in (False,True):
      roots=[2]*m+[-2]*m;g={2:c,-2:-c if kind=='su' else c};h={2:kappa(s)*c*c-C0*c,-2:kappa(s)*g[-2]**2-C0*g[-2]};n=len(roots)
      if adverse:
       if kind=='gl':n+=1
       else:roots[-1]=-3
      yield inp(roots,g,h,s,C0,n,kind,D,mode)
def target_case(i,s,style):
 D='Z[1/2]' if style=='localized-diagonal' else 'Z';C0=F(0) if style in ('localized-diagonal','integral-diagonal') else F(1 if style=='minimal-scalar' else 3,2**s)
 # Independently check valuation obstruction at p2 and p3, target congruence at small primes.
 def val2(n):
  v=0
  while n%2==0 and n: n//=2;v+=1
  return v
 tests=[]
 for p in (2,3,5,7,11,13,17,19):
  a=p**s;b=C0*a*(a-1);integral=coeff_ok(b,D);congr=(True if D=='Z[1/2]' and p==2 else integral and (b.numerator-(b.denominator if p==2 else 0))%p==0) # denominators dyadic; p odd invertible, b≡0 iff numerator divisible p
  tests.append({'prime':p,'a':a,'b':str(b),'coefficient_integral':integral,'Frobenius_congruence':congr})
 ok=all(x['coefficient_integral']and x['Frobenius_congruence']for x in tests);criterion=D=='Z[1/2]' or (style!='integral-diagonal' and s in (1,2,4));assert ok==criterion,(s,style,tests)
 return {'id':i,'input':{'family':'target-lift','weight':s,'C':str(C0),'ring':D,'style':style},'family':'target-lift','status':'pass' if ok else 'counterexample','admission_reason':'valid scalar Adams/Frobenius lift in declared family' if ok else 'second-order scalar Adams/Frobenius obstruction','independent':{'prime_checks':tests,'v2_3s_minus_1':val2(3**s-1),'required_v2':s,'p2_p3_no_scalar_lift_any_C':D=='Z' and s not in (1,2,4)}}
def tensor_grid():
 for s,C0,D,mode in SPECIAL:
  for c in (-2,-1,0,1,2):
   for m in (s,2*s):
    for choice in (0,1):
     for kind in ('poly','gl'):
      tuned=kappa(s)*c*c-C0*c;h=F(0) if choice==0 else tuned if coeff_ok(tuned,D) and tuned else F(1);a=inp([3]*m,{3:c},{3:h},s,C0,m,kind,D,mode);b=inp([-2]*2,{}, {},s,C0,2,kind,D,mode);yield a,b

def tensor_case(i,a,b):
 aa=classify(a)[0];bb=classify(b)[0];A=verify_series(a);B=verify_series(b);assert A['admitted']==aa and B['admitted']==bb;t=tensor(a,b);cc,why=classify(t);Q=verify_series(t);assert Q['admitted']==cc and (not(aa and bb) or cc),(i,a,b,t,why,Q);return {'id':i,'input':{'family':'tensor','first':a,'second':b},'family':'tensor','status':'pass' if aa and bb else 'counterexample' if cc else 'refused','first_admitted':aa,'second_admitted':bb,'product_admitted':cc,'product':t,'independent':Q}
def newton_grid():
 for s in range(1,6):
  for c in (1,2,3,4):
   for m in (2*s,2*s+1,3*s+1,4*s+1):yield inp([3]*m,{3:c},{},s,F(0),m,'gl','Z','diagonal-adams-only')
def main():
 st=time.perf_counter();out=[];i=1600
 for c in rank_grid():out.append(rec(i,c,'rank-polynomial'));i+=1
 assert i==2560
 for c in determinant_grid():out.append(rec(i,c,'determinant'));i+=1
 assert i==2800
 for s in range(1,41):
  for style in ('minimal-scalar','odd-multiple','localized-diagonal','integral-diagonal'):out.append(target_case(i,s,style));i+=1
 assert i==2960
 for a,b in tensor_grid():out.append(tensor_case(i,a,b));i+=1
 assert i==3120
 for c in newton_grid():out.append(rec(i,c,'diagonal-newton'));i+=1
 assert i==3200 and len(out)==1600 and len({json.dumps(x['input'],sort_keys=True) for x in out})==1600
 H.joinpath('cases.json').write_text(json.dumps(out,separators=(',',':')));summary={'ids':[1600,3199],'cases':len(out),'statuses':dict(collections.Counter(x['status'] for x in out)),'families':dict(collections.Counter(x['family'] for x in out)),'forced_integral_rank_lift_obstructions':sum(bool(x.get('forced_integral_second_order_lift_obstruction')) for x in out),'target_no_scalar_lift_any_C_controls':sum(bool(x.get('independent',{}).get('p2_p3_no_scalar_lift_any_C')) for x in out),'independent_series_checks':sum(x['family']!='target-lift' for x in out)+2*sum(x['family']=='tensor' for x in out),'seconds':time.perf_counter()-st,'cases_sha256':hashlib.sha256(H.joinpath('cases.json').read_bytes()).hexdigest()};H.joinpath('summary.json').write_text(json.dumps(summary,indent=2));print(summary)
if __name__=='__main__':main()

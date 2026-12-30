"""First extraction pivot under multiplicative syndrome charts.
Nonzero supported syndromes have at most 32 forbidden nonzero scalings.
This checks the exact coefficient identity; physical adaptive selector is not emitted.
"""
import json,sys,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'geo-r11/frozen/src/dqi_v8'))
import v8_model as V
M=V.M;P=[1]
for j in range(1,17):P=M.pmul(P,V.C.q(j))
assert len(P)==33 and all(P[:31]) and P[31]==0 and P[32]==1
ps=[M.mul(p,p) for p in P]
def coeff(err):
 S=M.syndromes(err)
 return [M.mul(p,S[2*j+4]) for j,p in enumerate(ps)],[M.mul(p,S[2*j+3]) for j,p in enumerate(ps)]
def calc(A,B,c):
 t=M.mul(c,c);a=M.mul(M.mul(t,t),M.peval(A,t));b=M.mul(M.mul(t,c),M.peval(B,t))
 return a^b,b
rng=random.Random(310721)
cases=[{83:1767,1182:3756,2526:3697}]
for w in range(1,36):
 for j in range(2):cases.append(V.make(rng,w)[0])
maxzeros=0;directchecks=0;first=0;data=[]
for i,err in enumerate(cases):
 A,B=coeff(err);assert any(A+B)
 roots=[c for c in range(1,4096) if calc(A,B,c)==(0,0)]
 assert len(roots)<=32
 choices=[c for c in range(1,34) if c not in roots];assert choices
 first+=1 not in choices
 for c in (1,choices[0],rng.randrange(1,4096)):
  transformed={M.mul(c,x):e for x,e in err.items()}
  _,Yd,_,_=V.data8(M.syndromes(transformed));assert calc(A,B,c)==Yd[0][0]
  directchecks+=1
 maxzeros=max(maxzeros,len(roots));data.append(dict(index=i,weight=len(err),bad_scalings=roots,best_of_first33=choices[0]))
print(json.dumps(dict(P_coefficients=P,zero_coeff_positions=[i for i,x in enumerate(P)if not x],cases=len(cases),total_scalings=len(cases)*4095,direct_word_checks=directchecks,max_bad_scalings=maxzeros,first_chart_failures=first,guaranteed_distinct_scales=33,rows=data),indent=2))

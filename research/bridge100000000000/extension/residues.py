"""Independent symbolic expansion and exhaustive local CRT rows."""
import sympy as S,json,math
from pathlib import Path
ROOT=Path(__file__).parent
B,C,D,E,F,p=S.symbols('B C D E F p')
cases={}
for s,mods in [(1,[16,9,5,7,31]),(2,[512,243,25,7,11,17,31])]:
 A=S.Integer(2)**s;a=p**s
 b=B*a*(a-1)/(A*(A-1))
 c=((a**3-a)*C+2*B*b*(a-A))/(A**3-A)
 d=((a**4-a)*D+B*(b*b+2*a*c)+3*C*a*a*b-b*(B*B+2*A*C)-3*c*A*A*B)/(A**4-A)
 e=((a**5-a)*E+B*(2*a*d+2*b*c)+C*(3*a*a*c+3*a*b*b)+4*D*a**3*b-b*(2*A*D+2*B*C)-c*(3*A*A*C+3*A*B*B)-4*d*A**3*B)/(A**5-A)
 f=((a**6-a)*F+B*(2*a*e+2*b*d+c*c)+C*(3*a*a*d+6*a*b*c+b**3)+D*(4*a**3*c+6*a*a*b*b)+5*E*a**4*b-b*(2*A*E+2*B*D+C*C)-c*(3*A*A*D+6*A*B*C+B**3)-d*(4*A**3*C+6*A*A*B*B)-5*e*A**4*B)/(A**6-A)
 poly=S.Poly(S.cancel(f/p),p,B,C,D,E,F);den=int(S.ilcm(*(x.q for x in poly.coeffs())))
 assert den==math.prod(mods)
 q=S.Poly(S.expand(poly.as_expr()*den),B,C,D,E,F)
 coeff=[q.coeff_monomial(u)for u in [B**5,B**3*C,B**2*D,B*C*C,B*E,C*D,F]]
 rs={}
 for m in mods:
  ell=next(k for k in (2,3,5,7,11,17,31)if m%k==0)
  rr=sorted({tuple(int(x.subs(p,j))%m for x in coeff)for j in range(m)if math.gcd(j,m)==1})
  er=tuple(int(x.subs(p,ell))%m for x in coeff)
  if m==31:
   v=(0,18,26,26,16,9,1)if s==1 else(0,2,19,14,23,22,1)
   assert all(tuple(x[-1]*u%m for u in v)==x for x in rr+[er])
   assert (er[-1]!=0 if s==1 else int(coeff[-1].subs(p,11))%m!=0)
  if s==2 and m==17:
   assert all(tuple(x[4]*u%m for u in (0,1,11,6,1,0,0))==x for x in rr+[er])
  if s==1 and m==7:
   assert all((x[1]-3*x[2])%7==0 and(x[3]-3*x[5])%7==0 for x in rr+[er])
  rs[m]=dict(unit_rows=rr,exception_prime=ell,exception_row=er)
 cases[s]=dict(denominator=den,coefficient_polynomials=[str(x)for x in coeff],residues=rs)
(ROOT/'residues.json').write_text(json.dumps(cases,indent=2)+'\n')
print(json.dumps(cases))

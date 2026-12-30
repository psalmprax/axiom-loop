"""Independent symbolic expansion from literal fifth coefficient + finite residue table."""
import sympy as S
import json,math
from pathlib import Path
ROOT=Path(__file__).parent
B,C,D,E,p=S.symbols('B C D E p')
cases={}
for s,mods in [(1,[8,3,5,7]),(2,[128,81,25,7,17])]:
    A=S.Integer(2)**s;a=p**s
    b=B*a*(a-1)/(A*(A-1))
    c=((a**3-a)*C+2*B*b*(a-A))/(A**3-A)
    d=((a**4-a)*D+B*(b*b+2*a*c)+3*C*a*a*b-b*(B*B+2*A*C)-3*c*A*A*B)/(A**4-A)
    e=((a**5-a)*E+B*(2*a*d+2*b*c)+C*(3*a*a*c+3*a*b*b)+4*D*a**3*b-b*(2*A*D+2*B*C)-c*(3*A*A*C+3*A*B*B)-4*d*A**3*B)/(A**5-A)
    poly=S.Poly(S.cancel(e/p),p,B,C,D,E);den=int(S.ilcm(*(x.q for x in poly.coeffs())))
    assert den==math.prod(mods)
    f=S.Poly(S.expand(poly.as_expr()*den),B,C,D,E)
    coeff=[f.coeff_monomial(u)for u in [B**4,B**2*C,B*D,C**2,E]]
    rs={}
    for m in mods:
        ell=next(k for k in (2,3,5,7,17)if m%k==0)
        rows=sorted({tuple(int(x.subs(p,j))%m for x in coeff)for j in range(m)if math.gcd(j,m)==1})
        rs[m]=dict(unit_rows=rows,exception_prime=ell,exception_row=[int(x.subs(p,ell))%m for x in coeff],exception_rhs=(den//5)%m if ell==5 else 0)
    cases[s]=dict(denominator=den,coefficient_polynomials=[str(x)for x in coeff],residues=rs)
(ROOT/'residues.json').write_text(json.dumps(cases,indent=2)+'\n')
print(json.dumps(cases))

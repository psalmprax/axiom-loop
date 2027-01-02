"""Independent exact dense matrix replay with SymPy's algebraic field.
Does not import the candidate compiler, simulator or field implementation.
"""
from sympy import QQ,sqrt,I
import json
from pathlib import Path
F=QQ.algebraic_field(sqrt(2),I);z,o=F.zero,F.one
r=F.from_sympy(sqrt(2)/2);j=F.from_sympy(I);t=r*(o+j)
N=("H","T","TD","X","Z","S","SD")
G1=tuple((a,0) for a in N)
G2=G1+tuple((a,1) for a in N)+(("CX",0,1),("CX",1,0),("CZ",0,1))
def gate(n,g):
    d=1<<n;M=[[z]*d for _ in range(d)];name,q=g[:2];bit=1<<q
    for input in range(d):
        if name=="H":
            M[input][input]=(-r if input&bit else r);M[input^bit][input]=r
        elif name=="X":M[input^bit][input]=o
        elif name=="CX":M[input^(1<<g[2]) if input&bit else input][input]=o
        elif name=="CZ":M[input][input]=-o if input&bit and input&(1<<g[2]) else o
        else:M[input][input]={"T":t,"TD":r*(o-j),"Z":-o,"S":j,"SD":-j}[name] if input&bit else o
    return tuple(tuple(row) for row in M)
def matmul(a,b):
    return tuple(tuple(sum((x*y for x,y in zip(row,col,strict=True) if x and y),z) for col in zip(*b)) for row in a)
def evaluate(w,n,gates):
    M=tuple(tuple(o if i==j else z for j in range(1<<n)) for i in range(1<<n))
    for a in w:M=matmul(gates[a],M)
    return M
def main():
    root=Path(__file__).parent
    a=json.loads((root/"compiler-receipt.json").read_text())["rows"]
    b=json.loads((root/"two-wire-receipt.json").read_text())["rows"]
    g1=[gate(1,g) for g in G1];g2=[gate(2,g) for g in G2]
    for x in a:assert evaluate(x["old"],1,g1)==evaluate(x["new"],1,g1)
    for x in b:
        m=evaluate(x["original"],2,g2)
        assert m==evaluate(x["rules"]["word"],2,g2)==evaluate(x["catalogue"]["word"],2,g2)
    assert evaluate([3,4,3,4],1,g1)!=evaluate([],1,g1)
    return dict(one_wire=len(a),two_wire=len(b),exact_comparisons=len(a)+2*len(b),global_phase_negative=True)
if __name__=="__main__":print(json.dumps(main(),indent=2))

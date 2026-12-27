"""Coherent occupation-sector contraction for connected two-layer passive rings."""
from functools import lru_cache
from math import comb, prod
from fractions import Fraction
from photon import occupation_factor, validate

H=((1,1),(1,-1))

def layer_norm(block):
    if len(block)!=2 or any(len(row)!=2 for row in block) or any(type(v) is not int for row in block for v in row):
        raise ValueError("two-by-two real integer blocks required")
    d=validate(block,(0,0))
    if d[0]!=d[1] or any(v==0 for row in block for v in row):
        raise ValueError("equal-norm nonzero mixing blocks required")
    return d[0]

@lru_cache(maxsize=16384)
def pair_coef(block, a, b, x):
    """Coefficient of z0^x z1^(a+b-x) in two-column polynomial."""
    if x<0 or x>a+b:
        return 0
    return sum(comb(a,k)*comb(b,x-k)*block[0][0]**k*block[1][0]**(a-k)*
               block[0][1]**(x-k)*block[1][1]**(b-x+k)
               for k in range(max(0,x-b),min(a,x)+1))

class Ring:
    """Mix local pairs then mix each right mode with the next left mode."""
    def __init__(self, inputs, first=H, second=H):
        if len(inputs)<4 or len(inputs)%2 or any(type(v) is not int or v<0 for v in inputs):
            raise ValueError("at least two complete nonnegative integer input pairs needed")
        self.inputs=tuple(inputs)
        self.n=len(inputs)//2
        self.first=tuple(map(tuple,first))
        self.second=tuple(map(tuple,second))
        self.scale=layer_norm(self.first)*layer_norm(self.second)
        self.totals=tuple(sum(inputs[2*i:2*i+2]) for i in range(self.n))
        self.local=tuple(tuple(pair_coef(self.first,inputs[2*i],inputs[2*i+1],x) for x in range(t+1)) for i,t in enumerate(self.totals))
        self.start=min(range(self.n),key=self.totals.__getitem__)
        self.denominator=occupation_factor(self.inputs)*self.scale**sum(inputs)

    def validate_output(self,q):
        if len(q)!=len(self.inputs) or any(type(v) is not int or v<0 for v in q):
            raise ValueError("invalid output")

    def contributions(self,q):
        self.validate_output(q)
        if sum(q)!=sum(self.inputs):
            return ()
        # Boundary occupation x0 fixes all other x by local conservation.
        # Keep signed products, not probabilities: intermediate paths interfere.
        paths=[]
        for boundary in range(self.totals[self.start]+1):
            x=boundary
            value=1
            occupations=[]
            for j in range(self.n):
                i=(self.start+j)%self.n
                nxt=(i+1)%self.n
                y=self.totals[i]-x
                observed_right=q[2*i+1]
                observed_next_left=q[2*nxt]
                xnext=observed_right+observed_next_left-y
                if xnext<0 or xnext>self.totals[nxt]:
                    value=0
                    break
                occupations.append(x)
                value*=self.local[i][x]*pair_coef(self.second,y,xnext,observed_right)
                x=xnext
                if not value:
                    break
            if value and x==boundary:
                paths.append((tuple(occupations),value))
        return tuple(paths)

    def coefficient(self,q):
        return sum(v for _,v in self.contributions(q))

    def probability(self,q):
        c=self.coefficient(q)
        return Fraction(c*c*occupation_factor(q),self.denominator)

    def full_transfer(self):
        """Independent full single-photon layer matrix product for comparison."""
        m=2*self.n
        a=[[0]*m for _ in range(m)]
        b=[[0]*m for _ in range(m)]
        for i in range(self.n):
            indices=(2*i,2*i+1)
            bridge=(2*i+1,2*((i+1)%self.n))
            for j in range(2):
                for k in range(2):
                    a[indices[j]][indices[k]]=self.first[j][k]
                    b[bridge[j]][bridge[k]]=self.second[j][k]
        return tuple(tuple(sum(b[i][k]*a[k][j] for k in range(m)) for j in range(m)) for i in range(m))

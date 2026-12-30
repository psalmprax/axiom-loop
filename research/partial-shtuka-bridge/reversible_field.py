"""Reference reversible XOR-target field oracles; not a synthesized gate count."""
from semilinear_equations import mul,power
from random import Random

def reference(a,b,m,p):
    c=0
    for i in range(m):
        if b>>i&1:c^=a<<i
    while c.bit_length()>m:c^=p<<(c.bit_length()-p.bit_length())
    return c

def multiply_oracle(a,b,t,m,p):
    return a,b,t^mul(a,b,m,p)

def inverse_oracle(a,t,m,p):
    return a,t^(power(a,(1<<m)-2,m,p) if a else 0)

def benchmark():
    rng=Random(42);out={}
    for m,p in ((3,11),(12,0x1053),(24,0x100001b)):
        cases=list((a,b) for a in range(8) for b in range(8)) if m==3 else [(rng.randrange(1<<m),rng.randrange(1<<m)) for _ in range(256)]
        for a,b in cases:
            t=rng.randrange(1<<m)
            assert mul(a,b,m,p)==reference(a,b,m,p)
            assert multiply_oracle(*multiply_oracle(a,b,t,m,p),m,p)==(a,b,t)
            assert inverse_oracle(*inverse_oracle(a,t,m,p),m,p)==(a,t)
            if a:assert reference(a,power(a,(1<<m)-2,m,p),m,p)==1
        out[m]=len(cases)
    return out
if __name__=="__main__":print(benchmark())

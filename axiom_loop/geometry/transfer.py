"""Learn reusable geometry rules from verified discoveries.

A learned chart is not indexed by task name. Its signature is the exact
output function space modulo input-affine functions. Enumerate invertible
linear coordinate changes on <=4 bits, match a new target's functional
subspace, transport gate controls and reconstruct outputs by exact linear
algebra. This is rule transfer, not training-label prediction.
"""
from functools import lru_cache
from .charts import Certificate,Basis,truth,combine,tables,verify,transformed,anf_baseline

@lru_cache(None)
def linear_maps(n):
    if not 1<=n<=4:raise ValueError("rule orbit enumeration capped at four bits")
    result=[]
    def visit(cols):
        if len(cols)==n:
            result.append(tuple(cols));return
        B=Basis(cols)
        for v in range(1,1<<n):
            if B.reduce(v)[0]:visit(cols+[v])
    visit([])
    return tuple(result)

def quotient_key(n,targets):
    # The affine base is the same for all problems at fixed n. Quotient
    # reduction avoids re-eliminating those rows for every transformed chart.
    B=Basis(truth(n))
    return Basis([B.reduce(t)[0]for t in targets]).key()

def instantiate(cert,cols,target):
    n=cert.input_bits
    # Coordinate x_j of the learned chart is row j of input map P.
    masks=[1]+[sum(((c>>j)&1)<<(k+1)for k,c in enumerate(cols))for j in range(n)]
    G=[]
    for a,b in cert.gates:
        aa,bb=combine(masks,a),combine(masks,b)
        G.append((aa,bb));masks.append(1<<(n+len(G)))
    transformed_outputs=[combine(masks,m)for m in cert.outputs]
    v,_=tables(Certificate(n,tuple(G),()))
    values=truth(n)+[combine(v,m)for m in transformed_outputs]
    R=Basis(values);out=[]
    for t in target:
        r,m=R.reduce(t)
        if r:raise ValueError("chart mismatch")
        out.append(combine([1<<j for j in range(n+1)]+transformed_outputs,m))
    c=Certificate(n,tuple(G),tuple(out))
    if not verify(c,target):raise AssertionError("independent transfer verification")
    return c

class RuleAtlas:
    def __init__(self):
        self.rules=[];self.targets=[];self.index={};self.transforms=0
    def add(self,cert,target):
        if not verify(cert,target):raise ValueError("unverified rule")
        n=cert.input_bits
        if n>4:raise ValueError("rule atlas limited to four bits")
        j=len(self.rules);self.rules.append(cert);self.targets.append(tuple(target))
        for cols in linear_maps(n):
            p=tuple(combine(cols,x)for x in range(1<<n))
            key=(n,quotient_key(n,[transformed(t,p)for t in target]))
            self.transforms+=1
            prev=self.index.get(key)
            if prev is None or cert.and_count<self.rules[prev[0]].and_count:self.index[key]=(j,cols)
    def lookup(self,n,target):
        v=self.index.get((n,quotient_key(n,target)))
        if v is None:return None
        return instantiate(self.rules[v[0]],v[1],target)

    def to_dict(self):
        return dict(version=1,rules=[dict(certificate=c.to_dict(),target=list(t))for c,t in zip(self.rules,self.targets)])
    @classmethod
    def from_dict(cls,data):
        if data.get('version')!=1:raise ValueError("atlas version")
        a=cls()
        for row in data['rules']:
            d=row['certificate'];c=Certificate(d['input_bits'],tuple(map(tuple,d['gates'])),tuple(d['outputs']))
            a.add(c,row['target']) # includes an independent full-domain check
        return a

"""Exact bounded Pauli batch query over immutable GTC frame snapshots."""
from collections import OrderedDict
from axiom_gtc.exact_frame_simulator import Cyclo,CZERO,FactoredFrameSimulator,ExactFrameSimulator,_mul,_conj,_iphase

class Local:
    def __init__(self,state,e,plan):
        self.state=state;self.e=2*e;self.plan=plan
        self.norm=None
    def pairs(self,x):
        key=(id(self),x);c=self.plan.pairs
        if key in c:
            c.move_to_end(key);return c[key]
        def generate():
            for b,a in self.state.items():
                t=b^x
                if b<=t and t in self.state:
                    yield b,_mul(_conj(self.state[t]),a)
        # Preflight a conservative bound before allocating a table.
        # Oversized factors stream directly, with no transient table.
        if len(self.state)>self.plan.max_pair_terms:return generate()
        terms=list(generate())
        # Bound stored entries, including charge for empty tables.
        cost=max(1,len(terms))
        if cost<=self.plan.max_pair_terms:
            while c and self.plan.stored_terms+cost>self.plan.max_pair_terms:
                _,v=c.popitem(last=False);self.plan.stored_terms-=max(1,len(v))
            c[key]=terms;self.plan.stored_terms+=cost
            self.plan.peak_terms=max(self.plan.peak_terms,self.plan.stored_terms)
        return terms
    def eval(self,x,z):
        key=(id(self),x,z);c=self.plan.values
        if key in c:
            c.move_to_end(key);return c[key]
        k=(x&z).bit_count()&3
        a=b=0
        for word,c0 in self.pairs(x):
            v=_iphase(c0,k)
            sign=1-2*((word&z).bit_count()&1)
            if x:
                a+=sign*(2*v[0]);b+=sign*(v[1]-v[3])
            else:
                a+=sign*v[0];b+=sign*v[1] # norm-product imaginary part zero
        if self.plan.max_values:
            if len(c)>=self.plan.max_values:c.popitem(last=False)
            c[key]=(a,b,self.e)
        return a,b,self.e

class Readout:
    def __init__(self,sim,max_pair_terms=65536,max_values=65536):
        if type(max_pair_terms)!=int or not 1<=max_pair_terms<=1000000:raise ValueError('pair budget')
        if type(max_values)!=int or not 0<=max_values<=1000000:raise ValueError('value budget')
        if not isinstance(sim,ExactFrameSimulator):raise TypeError('frame simulator')
        # Snapshot dictionaries, tableau and factor metadata; use only immutable private copies.
        self.n=sim.n;self.x=tuple((p.x,p.z,p.p)for p in sim._x);self.z=tuple((p.x,p.z,p.p)for p in sim._z)
        self.zero=getattr(sim,'_zero',False);self.pairs=OrderedDict();self.values=OrderedDict()
        self.stored_terms=self.peak_terms=0;self.max_pair_terms=max_pair_terms;self.max_values=max_values
        parts=sim._factors if isinstance(sim,FactoredFrameSimulator) else {(1<<sim.n)-1:(sim._state,sim._exp)}
        self.locals=[(m,Local(dict(s),e,self))for m,(s,e) in parts.items()]
        for _,loc in self.locals:loc.norm=loc.eval(0,0)
    def inverse(self,x,z,p):
        if any(type(q)!=int or not 0<=q<1<<self.n for q in (x,z)):raise ValueError('physical Pauli mask')
        if p is None:p=(x&z).bit_count()&3
        if type(p)!=int or not 0<=p<=3:raise ValueError('physical Pauli phase')
        X=Z=0
        for mask,rows in ((x,self.x),(z,self.z)):
            while mask:
                bit=mask&-mask;a,b,c=rows[bit.bit_length()-1]
                p+=c+2*((Z&a).bit_count()&1);X^=a;Z^=b;mask^=bit
        p&=3
        if (p+(X&Z).bit_count())&1:raise ValueError('expectation requires Hermitian Pauli')
        return X,Z,p
    def expectation(self,x,z,p=None):
        X,Z,k=self.inverse(x,z,p)
        if self.zero:return CZERO
        a,b,e=1,0,0
        for m,local in self.locals:
            x,z=X&m,Z&m
            if x|z:
                k-=(x&z).bit_count()&3;c,d,f=local.eval(x,z)
            else:c,d,f=local.norm
            if not(c or d):return CZERO
            if d==0 and c==1<<f:continue
            a,b,e=a*c+2*b*d,a*d+b*c,e+f
            # Repeated dyadic normalization caps integer growth.
            while e and not((a|b)&1):a>>=1;b>>=1;e-=1
        if k&1:raise AssertionError('local Hermitian phases aggregate to real')
        if k&2:a,b=-a,-b
        return Cyclo((a,b,0,-b),e)
    def batch(self,queries):
        if not isinstance(queries,(list,tuple)) or len(queries)>4096:raise ValueError('query budget')
        return [self.expectation(*q)for q in queries]

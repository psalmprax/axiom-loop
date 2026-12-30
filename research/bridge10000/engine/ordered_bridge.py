"""Opt-in finite ordered matrix/operator contraction. Existing scalar engine unchanged.
Exact Q and Q(i), order-preserving elimination, certified commuting crossings."""
from fractions import Fraction as F
from dataclasses import dataclass
from itertools import product
from math import prod
from collections import Counter
import json,hashlib,re
MAX_ASSIGNMENTS=20000
MAX_FACTORS=64
MAX_DIM=4
class Refused(ValueError):
    def __init__(self,msg,witness=None):super().__init__(msg);self.witness=witness
def need(test,msg,witness=None):
    if not test:raise Refused(msg,witness)
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def scalar(x):
    if type(x)is int:return F(x)
    need(type(x)is str and len(x)<=128 and re.fullmatch(r'[+-]?\d+(?:/[1-9]\d*)?',x) is not None,'exact rational entry required')
    return F(x)
def entry(k,x):
    if k=='Q':return scalar(x)
    need(type(x)is list and len(x)==2,'Q(i) entry is [real,imag]')
    return scalar(x[0]),scalar(x[1])
def encscalar(k,x):return str(x)if k=='Q'else [str(x[0]),str(x[1])]
class Algebra:
    def __init__(self,k,n):
        self.k,self.n=k,n
        self.z=F(0) if k=='Q'else (F(0),F(0));self.u=F(1)if k=='Q'else (F(1),F(0))
        self.zero=(self.z,)*(n*n)
        self.identity=tuple(self.u if i==j else self.z for i in range(n)for j in range(n))
    def addentry(self,x,y):
        return x+y if self.k=='Q'else (x[0]+y[0],x[1]+y[1])
    def mulentry(self,x,y):
        return x*y if self.k=='Q'else (x[0]*y[0]-x[1]*y[1],x[0]*y[1]+x[1]*y[0])
    def add(self,A,B):return tuple(self.addentry(x,y)for x,y in zip(A,B))
    def mul(self,A,B):
        n=self.n;out=[self.z]*(n*n)
        # outer-product implementation, unlike the independent dot-product oracle
        for k in range(n):
            for i in range(n):
                for j in range(n):
                    t=i*n+j;out[t]=self.addentry(out[t],self.mulentry(A[i*n+k],B[k*n+j]))
        return tuple(out)
    def enc(self,A):return [[encscalar(self.k,A[i*self.n+j])for j in range(self.n)]for i in range(self.n)]
@dataclass(frozen=True)
class Factor:scope:tuple; values:tuple
@dataclass(frozen=True)
class Graph:field:str;dimension:int;dims:dict;factors:tuple;keep:tuple

def parse(spec):
    need(type(spec)is dict and set(spec)=={'field','dimension','variables','factors','keep'},'invalid ordered graph keys')
    k=spec['field'];n=spec['dimension'];need(k in ('Q','Q(i)'),'unknown exact coefficient field')
    need(type(n)is int and 1<=n<=MAX_DIM,'matrix dimension outside supported bound')
    d=spec['variables'];need(type(d)is dict and all(type(v)is str and v and type(x)is int and 1<=x<=16 for v,x in d.items()),'invalid variables')
    need(len(d)<=20 and prod(d.values())<=MAX_ASSIGNMENTS,'bounded complete oracle resource limit')
    keep=spec['keep'];need(type(keep)is list and all(type(v)is str and v in d for v in keep)and len(set(keep))==len(keep),'invalid output axes')
    fs=spec['factors'];need(type(fs)is list and len(fs)<=MAX_FACTORS,'factor list or limit')
    factors=[]
    for f in fs:
        need(type(f)is dict and set(f)=={'scope','values'},'invalid factor fields')
        scope=f['scope'];vals=f['values'];need(type(scope)is list and all(type(v)is str and v in d for v in scope)and len(set(scope))==len(scope),'invalid factor axes')
        need(type(vals)is list and len(vals)==prod(d[v]for v in scope),'table shape mismatch')
        matrices=[]
        for A in vals:
            need(type(A)is list and len(A)==n and all(type(r)is list and len(r)==n for r in A),'matrix shape mismatch')
            matrices.append(tuple(entry(k,x)for row in A for x in row))
        factors.append(Factor(tuple(scope),tuple(matrices)))
    return Graph(k,n,dict(d),tuple(factors),tuple(keep))
def assignments(scope,d):return product(*(range(d[v])for v in scope))
def offset(scope,env,d):
    q=0
    for v in scope:q=q*d[v]+env[v]
    return q
def at(f,e,d):return f.values[offset(f.scope,e,d)]
def table_digest(f,A):return digest({'scope':f.scope,'values':[A.enc(m)for m in f.values]})
def output(g,A,vals):return {'field':g.field,'dimension':g.dimension,'axes':list(g.keep),'shape':[g.dims[v]for v in g.keep],'values':[A.enc(m)for m in vals]}

def crossing_certificate(f,g,d,A):
    scope=list(dict.fromkeys((*f.scope,*g.scope)));n=0;products=[]
    for x in assignments(scope,d):
        e=dict(zip(scope,x));L,R=at(f,e,d),at(g,e,d);AB=A.mul(L,R);BA=A.mul(R,L);n+=1
        if AB!=BA:
            return {'commute':False,'assignments_checked':n,'witness':{'assignment':e,'AB':A.enc(AB),'BA':A.enc(BA),'left':A.enc(L),'right':A.enc(R)}}
        products.append(A.enc(AB))
    return {'commute':True,'assignments_checked':n,'product_digest':digest(products)}

def evaluate(spec,order=None,strategy='auto'):
    g=parse(spec);A=Algebra(g.field,g.dimension);rest=[v for v in g.dims if v not in g.keep]
    need(strategy in ('auto','contiguous','commute'),'unknown elimination strategy')
    order=rest if order is None else order
    need(isinstance(order,(list,tuple))and all(type(v)is str for v in order)and len(order)==len(rest)and set(order)==set(rest),'elimination order must cover hidden axes exactly')
    ops=Counter(multiply=0,add=0,commutation_matrix_multiply=0);fs=list(g.factors);trace=[]
    def contract(factors,axes,elim=None):
        vals=[]
        for a in assignments(axes,g.dims):
            e=dict(zip(axes,a));s=A.zero
            for x in range(g.dims[elim])if elim is not None else (None,):
                if elim is not None:e[elim]=x
                p=A.identity
                for f in factors:p=A.mul(p,at(f,e,g.dims));ops['multiply']+=1
                s=A.add(s,p);ops['add']+=1
            vals.append(s)
        return Factor(tuple(axes),tuple(vals))
    for v in order:
        touched=[i for i,f in enumerate(fs)if v in f.scope];checked=[];witness=None
        if not touched:
            # Scalar multiple of identity is central; this factor may be appended harmlessly.
            new=contract([],[],v);fs.append(new);kind='absent_identity';selected=[]
        else:
            lo,hi=touched[0],touched[-1];selected=list(range(lo,hi+1));kind='contiguous'
            if strategy!='contiguous'and len(touched)<len(selected):
                touched_set=set(touched);gaps=[j for j in selected if j not in touched_set]
                # Stable gather left: a gap at j crosses only later touched factors.
                for j in gaps:
                    for i in touched:
                        if i<=j:continue
                        c=crossing_certificate(fs[j],fs[i],g.dims,A)
                        ops['commutation_matrix_multiply']+=2*c['assignments_checked']
                        checked.append({'gap_index':j,'touched_index':i,**c})
                        if not c['commute']:
                            witness={'eliminate':v,'gap_index':j,'touched_index':i,**c['witness']};break
                    if witness:break
                if witness and strategy=='commute':raise Refused('noncommuting crossing blocks compact elimination',witness)
                if witness is None:selected=touched;kind='commuting_gather'
            chosen=[fs[i]for i in selected]
            axes=[x for x in g.dims if x!=v and any(x in f.scope for f in chosen)]
            new=contract(chosen,axes,v)
            # selected factors in original order replaced at first occurrence; untouched gaps stay ordered.
            chosen_set=set(selected);fs=[f for j,f in enumerate(fs[:lo])]+[new]+[f for j,f in enumerate(fs)if j>=lo and j not in chosen_set]
        trace.append({'eliminate':v,'mode':kind,'selected_indices':selected,'crossings':checked,'fallback_witness':witness,'output_scope':list(new.scope),'output_digest':table_digest(new,A),'table_entries':len(new.values)})
    final=contract(fs,list(g.keep))
    return {'output':output(g,A,final.values),'order':list(order),'strategy':strategy,'trace':trace,'operations':dict(ops),'final_factor_digest':table_digest(final,A)}

def oracle(spec):
    """Independent literal ordered multiplication over all complete assignments.
    No intermediate elimination, commute-proofs, or operator rearrangements."""
    g=parse(spec);n=g.dimension;k=g.field;A=Algebra(k,n);q=tuple(g.dims);buckets=[[]for _ in range(prod(g.dims[v]for v in g.keep))]
    def independent_mul(X,Y):
        if k=='Q':return tuple(sum((X[i*n+l]*Y[l*n+j]for l in range(n)),F(0))for i in range(n)for j in range(n))
        out=[]
        for i in range(n):
            for j in range(n):
                re=im=F(0)
                for l in range(n):
                    x,y=X[i*n+l];a,b=Y[l*n+j];re+=x*a-y*b;im+=x*b+y*a
                out.append((re,im))
        return tuple(out)
    for x in product(*(range(g.dims[v])for v in q)):
        e=dict(zip(q,x));m=A.identity
        for f in g.factors:
            idx=sum(e[v]*prod(g.dims[w]for w in f.scope[i+1:])for i,v in enumerate(f.scope))
            m=independent_mul(m,f.values[idx])
        idx=sum(e[v]*prod(g.dims[w]for w in g.keep[i+1:])for i,v in enumerate(g.keep));buckets[idx].append(m)
    vals=[]
    for terms in buckets:
        if k=='Q':vals.append(tuple(sum((m[j]for m in terms),F(0))for j in range(n*n)))
        else:vals.append(tuple((sum((m[j][0]for m in terms),F(0)),sum((m[j][1]for m in terms),F(0)))for j in range(n*n)))
    return output(g,A,vals)
def certify(spec,order=None,strategy='auto'):
    r=evaluate(spec,order,strategy);o=oracle(spec);need(r['output']==o,'independent ordered oracle disagreement')
    return {'schema':'finite-ordered-bridge/v1','spec_sha256':digest(spec),'oracle_sha256':digest(o),**r}
def verify(spec,c):
    try:return type(c)is dict and c.get('schema')=='finite-ordered-bridge/v1' and certify(spec,c.get('order'),c.get('strategy'))==c
    except (Refused,TypeError,KeyError,ValueError):return False
def optimize(spec):
    """Compare exact execution-matrix-op counts; commutation proof overhead separately reported."""
    g=parse(spec);rest=[v for v in g.dims if v not in g.keep]
    base=certify(spec,rest,'contiguous');cand=[base,certify(spec,list(reversed(rest)),'contiguous'),certify(spec,rest,'auto'),certify(spec,list(reversed(rest)),'auto')]
    need(all(c['output']==base['output']for c in cand),'candidate changed ordered result')
    cost=lambda c:c['operations']['multiply']+c['operations']['add']
    best=min(cand,key=lambda c:(cost(c),c['operations']['commutation_matrix_multiply']))
    return {'baseline_execution_ops':cost(base),'selected_execution_ops':cost(best),'admitted':cost(best)<cost(base),'saved_ops':cost(base)-cost(best),'selected_proof_matrix_multiplies':best['operations']['commutation_matrix_multiply'],'certificate':best}

def basis_transport(spec,basis):
    """Common exact invertible rational basis P, valid also for Q(i) operators.
    All factors transform by P^-1 A P, never independent per-factor bases.
    Pure coordinate statement, not a physical unitary or probability claim.
    """
    g=parse(spec);n=g.dimension
    need(type(basis)is list and len(basis)==n and all(type(row)is list and len(row)==n for row in basis),'basis shape mismatch')
    M=[[scalar(x)for x in row]for row in basis];left=[row+[F(i==j)for j in range(n)]for i,row in enumerate(M)]
    for j in range(n):
        pivot=next((i for i in range(j,n)if left[i][j]),None);need(pivot is not None,'noninvertible basis')
        left[j],left[pivot]=left[pivot],left[j];a=left[j][j];left[j]=[x/a for x in left[j]]
        for i in range(n):
            if i==j:continue
            a=left[i][j];left[i]=[x-a*y for x,y in zip(left[i],left[j])]
    inv=[row[n:]for row in left]
    A=Algebra(g.field,n)
    def lift(B):return tuple(x if g.field=='Q'else (x,F(0))for r in B for x in r)
    P,Pi=lift(M),lift(inv);need(A.mul(P,Pi)==A.identity and A.mul(Pi,P)==A.identity,'inverse check failed')
    def conj(x):return A.mul(A.mul(Pi,x),P)
    target={'field':g.field,'dimension':n,'variables':g.dims,'keep':list(g.keep),'factors':[{'scope':list(f.scope),'values':[A.enc(conj(x))for x in f.values]}for f in g.factors]}
    a=certify(spec);b=certify(target);expected=[A.enc(conj(tuple(entry(g.field,v)for row in mat for v in row)))for mat in a['output']['values']]
    need(expected==b['output']['values'],'basis transported operator changed ordered output')
    return {'source':a,'target':b,'transported_spec':target,'basis':[[str(x)for x in row]for row in M],'inverse_basis':[[str(x)for x in row]for row in inv],'exact_operator_similarity':True}

"""Proof-bound adaptive classical execution for finite Clifford+T circuits.

The common query is exact basis probability after |0...0>. Compilation uses
only explicit unitary identities and a tracked output permutation. A static
structure estimate routes to path-sum or frame simulation; numerical timings
are never used to choose a held-out circuit. Dense exact arithmetic provides
an independent bounded baseline and fail-closed fallback. No quantum advantage
or arbitrary-width statevector claim is implied.
"""
from collections import Counter
from .model import digest

ARITY={**dict.fromkeys(('H','X','Y','Z','S','SDG','T','TDG'),1),**dict.fromkeys(('CX','CZ','SWAP'),2),**dict.fromkeys(('CCX','CCZ'),3)}
PHASE={'T':1,'S':2,'Z':4,'SDG':6,'TDG':7}
PHASE_FORM={0:(),1:('T',),2:('S',),3:('S','T'),4:('Z',),5:('Z','T'),6:('SDG',),7:('TDG',)}
INV={'S':'SDG','SDG':'S','T':'TDG','TDG':'T'}
DIAGONAL=set(PHASE)|{'CZ','CCZ'}
TOGGLE={'X','CX','CCX'}


def validate(n,gates):
    if type(n) is not int or not 1<=n<=256 or not isinstance(gates,(tuple,list)) or len(gates)>20000:raise ValueError('circuit cap')
    out=[]
    for gate in gates:
        if not isinstance(gate,(list,tuple)) or not gate:raise ValueError('gate schema')
        op,*q=gate
        if op=='CNOT':op='CX'
        if op not in ARITY or len(q)!=ARITY[op] or any(type(i) is not int or not 0<=i<n for i in q) or len(set(q))!=len(q):raise ValueError('gate operands')
        if op in ('CZ','CCZ','SWAP'):q=sorted(q)
        if op=='CCX':q=sorted(q[:-1])+q[-1:]
        out.append((op,*q))
    return out


def canonical_gate(g):
    op,*q=g
    if op in ('CZ','CCZ','SWAP'):q.sort()
    if op=='CCX':q=sorted(q[:-1])+q[-1:]
    return (op,*q)


def commute(left,right):
    """Conservative exact commutation, including phase, not up to sign."""
    a,*p=left;b,*q=right;P,Q=set(p),set(q)
    if not P&Q:return True
    if a in DIAGONAL and b in DIAGONAL:return True
    if a in TOGGLE and b in TOGGLE:return p[-1] not in q[:-1] and q[-1] not in p[:-1]
    if a in DIAGONAL and b in TOGGLE:return q[-1] not in P
    if b in DIAGONAL and a in TOGGLE:return p[-1] not in Q
    return left==right


def remap_basis(index,perm):
    if type(index) is not int or not 0<=index<1<<len(perm) or sorted(perm)!=list(range(len(perm))):raise ValueError('basis/permutation')
    return sum(((index>>q)&1)<<p for q,p in enumerate(perm))


def rewrite(n,gates,*,limit=20000,lookback=64):
    """Unitary SWAP-frame mapping and exact local cancellation/fusion proof."""
    if type(limit) is not int or not 1<=limit<=50000 or type(lookback) is not int or not 1<=lookback<=128:raise ValueError('rewrite cap')
    source=validate(n,gates);perm=list(range(n));mapped=[]
    for op,*q in source:
        if op=='SWAP':a,b=q;perm[a],perm[b]=perm[b],perm[a]
        else:mapped.append(canonical_gate((op,*(perm[x] for x in q))))
    cur=list(mapped);steps=[];i=0
    while i<len(cur) and len(steps)<limit:
        # Adjacent H(target)-CX-H(target) is exactly CZ, and vice versa.
        if i+2<len(cur) and cur[i][0]=='H' and cur[i+2]==cur[i] and cur[i+1][0] in ('CX','CZ'):
            h=cur[i][1];p=cur[i+1];op,*q=p
            if op=='CX' and h==q[-1] or op=='CZ' and h in q:
                c=next(x for x in q if x!=h);new=canonical_gate(('CZ' if op=='CX' else 'CX',c,h));steps.append({'kind':'color','indices':[i,i+1,i+2],'replacement':[new]});cur[i:i+3]=[new];i=max(0,i-lookback);continue
        g=cur[i];hit=False
        for j in range(i-1,max(-1,i-lookback-1),-1):
            h=cur[j]
            # Commute g left through the intervening gates, not h itself.
            if g[0] in PHASE and h[0] in PHASE and g[1:]==h[1:]:
                k=(PHASE[g[0]]+PHASE[h[0]])%8;new=[(op,g[1]) for op in PHASE_FORM[k]]
                # Avoid equal-size rewrites; ensure termination independent of seed.
                if len(new)<2:
                    steps.append({'kind':'phase','indices':[j,i],'replacement':new});cur[j:i+1]=new+cur[j+1:i];i=max(0,j-lookback);hit=True;break
            if h==(INV.get(g[0],g[0]),*g[1:]):
                steps.append({'kind':'cancel','indices':[j,i],'replacement':[]});cur[j:i+1]=cur[j+1:i];i=max(0,j-lookback);hit=True;break
            if not commute(g,h):break
        if not hit:i+=1
    return {'schema':'axiom.virtual-rewrite/v1','n':n,'source':source,'mapped':mapped,'output_permutation':perm,'steps':steps,'selected':cur,'source_id':digest(source),'candidate_id':digest([cur,perm]),'truncated':i<len(cur)}


def shape(n,gates):
    # Upper bound on affine path dimension after fixing the output bitstring.
    # CCX is H(CCZ)H; diagonal gates do not change affine support.
    vals=[0]*n;h=0;counts=Counter(op for op,*_ in gates)
    for op,*q in gates:
        if op=='CCX':h+=2;vals[q[-1]]=1<<h
        elif op=='H':h+=1;vals[q[0]]=1<<h
        elif op=='CX':vals[q[1]]^=vals[q[0]]
        elif op=='SWAP':a,b=q;vals[a],vals[b]=vals[b],vals[a]
    piv={}
    for row in vals:
        while row:
            k=row.bit_length()-1
            if k in piv:row^=piv[k]
            else:piv[k]=row;break
    free=h-len(piv)
    # Exact frame decomposition support bound (T two terms; CCZ eight terms).
    frame=counts['T']+counts['TDG']+3*(counts['CCX']+counts['CCZ'])
    last_magic=max((i for i,(op,*_) in enumerate(gates) if op in ('T','TDG','CCX','CCZ')),default=-1)
    prefix=components(n,gates[:last_magic+1]) if last_magic>=0 else []
    magic_prefix_width=max((len(c['wires']) for c in prefix),default=0)
    return {'hadamards':h,'output_rank':len(piv),'path_free_upper':free,'frame_log2_support_upper':frame,'magic_prefix_max_component_width':magic_prefix_width,'gates':len(gates)}


def choose_route(n,gates,*,path_branch_budget=1<<20,frame_support_cap=65536,dense_limit=12):
    s=shape(n,gates);p=s['path_free_upper'];f=s['frame_log2_support_upper'];cap=path_branch_budget.bit_length()-1;fc=frame_support_cap.bit_length()-1
    # Fixed structural rule, independent of benchmark outputs and measured time.
    routes=[]
    # A Clifford-only tail after disconnected magic preparation does not
    # increase frame coefficient factor coupling during unitary execution.
    # Subsequent basis queries may still force factor merges, so retain caps.
    if f and f>fc and s['magic_prefix_max_component_width']<=2:routes.append((0,'frame-factored'))
    if p<=cap:routes.append((p+2,'path'))
    if f<=fc:routes.append((f+3,'frame' if f==0 else 'frame-factored'))
    if n<=dense_limit:routes.append((n+2,'dense'))
    routes.sort()
    # The upper estimates are conservative. Try bounded structured backends
    # even if worst case exceeds cap, since exact elimination may still win.
    names=[r for _,r in routes]
    for r in ('path','frame-factored','frame'):
        if r not in names:names.append(r)
    return {'shape':s,'routes':names,'dense_limit':dense_limit,'path_branch_budget':path_branch_budget,'frame_support_cap':frame_support_cap}


def ringmul(a,b):
    c=[0]*4
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            k=i+j;c[k%4]+=int(x)*int(y)*(1 if k<4 else -1)
    return tuple(c)


def conjugate(a):return (int(a[0]),-int(a[3]),-int(a[2]),-int(a[1]))


def canonical_prob(coeff,exponent):
    c=tuple(int(i) for i in coeff);e=int(exponent)
    if len(c)!=4 or e<0:raise ValueError('probability ring contract')
    if conjugate(c)!=c:raise ValueError('probability not real')
    if not any(c):return ((0,0,0,0),0)
    while e and all(x%2==0 for x in c):c=tuple(x//2 for x in c);e-=1
    return c,e


def amplitude_probability(coeff,h):return canonical_prob(ringmul(coeff,conjugate(coeff)),h)


def components(n,gates):
    """Disjoint tensor factors proved by support, including idle qubits."""
    parent=list(range(n))
    def root(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    for _,*q in gates:
        for b in q[1:]:parent[root(b)]=root(q[0])
    groups={}
    for i in range(n):groups.setdefault(root(i),[]).append(i)
    # One stable pass distributes the gates to components. Avoid O(n*gates)
    # repeated circuit scans on many disjoint factors.
    loc={};by_root={};factors=[]
    for key,wires in sorted(groups.items(),key=lambda x:x[1][0]):
        f={'wires':wires,'gates':[]};factors.append(f);by_root[key]=f
        for i,q in enumerate(wires):loc[q]=i
    for op,*q in gates:by_root[root(q[0])]['gates'].append((op,*(loc[x] for x in q)))
    return factors


def project_basis(index,wires):return sum(((index>>q)&1)<<i for i,q in enumerate(wires))


def dense_exact(n,gates,*,limit=12):
    """Independent exact dense cyclotomic baseline, |0> input.

    Use int64 only when the number of Hadamards guarantees each coefficient
    fits; Python big integers otherwise. State is Z[zeta8]/sqrt(2)^h.
    """
    import numpy as np
    g=validate(n,gates)
    if n>limit:raise ValueError('dense width cap')
    hmax=sum(op=='H' for op,*_ in g);dtype=np.int64 if hmax<=59 else object
    N=1<<n;index=np.arange(N,dtype=np.int64);v=np.zeros((N,4),dtype=dtype);v[0,0]=1;h=0
    def phase(rows,k):
        if not k:return
        b=v[rows].copy();c=np.empty_like(b)
        for j in range(4):
            i=j+k;c[:,i%4]=b[:,j] if i%8<4 else -b[:,j]
        v[rows]=c
    for op,*q in g:
        a=q[0];A=1<<a;on=(index&A)!=0
        if op=='H':
            i=index[~on];j=i|A;x=v[i].copy();y=v[j].copy();v[i]=x+y;v[j]=x-y;h+=1
        elif op in PHASE:phase(on,PHASE[op])
        elif op in ('CZ','CCZ'):
            mask=sum(1<<x for x in q);phase((index&mask)==mask,4)
        elif op in ('X','Y','CX','CCX','SWAP'):
            if op=='Y':phase(on,4);phase(slice(None),2)
            if op in ('X','Y'):p=index^A
            elif op=='SWAP':B=1<<q[1];p=index^(((index&A)!=0)!=((index&B)!=0)).astype(np.int64)*(A|B)
            else:
                mask=sum(1<<x for x in q[:-1]);p=index^(((index&mask)==mask).astype(np.int64)<<q[-1])
            v=v[p]
        else:raise ValueError('dense gate')
    return v,h


def dense_numeric(n,gates,queries,*,limit=16):
    """Conventional complex128 dense reference for actual runtime diagnostics."""
    import numpy as np
    g=validate(n,gates)
    if n>limit:raise ValueError('numerical dense width cap')
    index=np.arange(1<<n,dtype=np.int64);v=np.zeros(len(index),np.complex128);v[0]=1;z=np.exp(1j*np.pi/4)
    for op,*q in g:
        A=1<<q[0];on=(index&A)!=0
        if op=='H':
            i=index[~on];j=i|A;x=v[i].copy();y=v[j].copy();v[i]=(x+y)/np.sqrt(2);v[j]=(x-y)/np.sqrt(2)
        elif op in PHASE:v[on]*=z**PHASE[op]
        elif op in ('CZ','CCZ'):
            m=sum(1<<x for x in q);v[(index&m)==m]*=-1
        elif op in ('X','Y','CX','CCX','SWAP'):
            if op=='Y':v[on]*=-1;v*=1j
            if op in ('X','Y'):p=index^A
            elif op=='SWAP':B=1<<q[1];p=index^(((index&A)!=0)!=((index&B)!=0)).astype(np.int64)*(A|B)
            else:
                m=sum(1<<x for x in q[:-1]);p=index^(((index&m)==m).astype(np.int64)<<q[-1])
            v=v[p]
        else:raise ValueError('dense gate')
    return [float(abs(v[x])**2) for x in queries]


def sign_root2(a,b):
    if a==0:return (b>0)-(b<0)
    if b==0:return (a>0)-(a<0)
    if (a>0)==(b>0):return 1 if a>0 else -1
    r=a*a-2*b*b
    return ((r>0)-(r<0))*(1 if a>0 else -1)


def probability_in_unit_interval(p):
    c,e=p;a,b,_,_=c
    return sign_root2(a,b)>=0 and sign_root2((1<<e)-a,-b)>=0


def probability_float(p):
    """Diagnostic approximation only; canonical integers are retained."""
    import math
    c,e=p;a,b,_,_=c
    if not any(c):return 0.0
    shift=max(0,max(abs(x).bit_length() for x in c)-52)
    return math.ldexp(float(a>>shift)+math.sqrt(2)*float(b>>shift),shift-e)


def execute_component(n,gates,queries,*,path_branch_budget,frame_support_cap,dense_limit):
    """One factor, static route plan with explicit bounded rejection ledger."""
    route=choose_route(n,gates,path_branch_budget=path_branch_budget,frame_support_cap=frame_support_cap,dense_limit=dense_limit);ledger=[]
    for r in route['routes']:
        try:
            if r=='path':
                from scientia_x.quantum_path_discovery import compile_circuit
                obj=compile_circuit(n,gates,term_budget=50000,max_paths=4096)
                results=[obj.amplitude(i,branch_budget=path_branch_budget) for i in queries];p=[amplitude_probability(x.numerator,x.hadamards) for x in results]
                stats={'queries':[x.stats for x in results]}
            elif r in ('frame','frame-factored'):
                from axiom_gtc.exact_frame_simulator import ExactFrameSimulator,FactoredFrameSimulator
                obj=(FactoredFrameSimulator if r=='frame-factored' else ExactFrameSimulator)(n,max_support=frame_support_cap,max_steps=20000)
                for op,*q in gates:obj.gate(op,*q)
                raw=[obj.basis_probability(i) for i in queries]
                p=[frame_probability(x) for x in raw];stats=obj.metrics()
            else:
                v,h=dense_exact(n,gates,limit=dense_limit);p=[amplitude_probability(v[i],h) for i in queries]
                stats={'amplitude_slots':len(v),'coefficient_storage_bytes':int(v.nbytes),'object_dtype':str(v.dtype)=='object'}
            if any(not probability_in_unit_interval(x) for x in p):raise ArithmeticError('result outside exact probability bounds')
            return {'status':'EXACT','backend':r,'probabilities':p,'route_plan':route,'ledger':ledger,'stats':stats}
        except (ValueError,ArithmeticError,ImportError,RuntimeError) as e:ledger.append({'backend':r,'status':'REJECTED_OR_BOUNDED','reason':str(e)})
    return {'status':'BOUNDED_STOP','route_plan':route,'ledger':ledger}


def frame_probability(x):
    """Normalize common GTC Cyclo result. Explicit contract, no numeric cast."""
    if hasattr(x,'coeffs') and hasattr(x,'exp'):return canonical_prob(x.coeffs,x.exp)
    if hasattr(x,'coeff') and hasattr(x,'exp'):return canonical_prob(x.coeff,x.exp)
    if isinstance(x,dict):return canonical_prob(x['coefficients'],x['denominator_exponent'])
    if isinstance(x,(tuple,list)) and len(x)==2:return canonical_prob(x[0],x[1])
    raise ValueError('unsupported frame probability contract')


def _execute(spec,*,path_branch_budget=100000,frame_support_cap=65536,dense_limit=12,share_identical=True,_prepared=None):
    """Cross-representation exact basis probability, including tensor factors.

    Independent APEDP rewrite and disjoint factor admission are mandatory.
    Fail closed if independent verifier unavailable; no caller override.
    """
    if not isinstance(spec,dict) or set(spec)!={'n','circuit','queries'} or not isinstance(spec['queries'],dict) or set(spec['queries'])!={'basis_probabilities'}:raise ValueError('query schema')
    n=spec['n'];g=validate(n,spec['circuit']);queries=spec['queries']['basis_probabilities']
    if not isinstance(queries,(list,tuple)) or not 1<=len(queries)<=64 or any(type(i) is not int or not 0<=i<1<<n for i in queries):raise ValueError('basis query cap')
    if type(path_branch_budget) is not int or not 1<=path_branch_budget<=1<<20 or type(frame_support_cap) is not int or not 1<=frame_support_cap<=1<<20 or type(dense_limit) is not int or not 1<=dense_limit<=16:raise ValueError('execution budgets')
    if _prepared is None:
        rewrite_receipt,certificate,factors,component_certificate=admit_source(n,g);cache=None
    else:
        rewrite_receipt,certificate,factors,component_certificate,cache=_prepared._snapshot(n,g,path_branch_budget,frame_support_cap,dense_limit)
        factors=[{'wires':list(x['wires']),'gates':[tuple(y) for y in x['gates']]} for x in factors]
    mapped=[remap_basis(i,rewrite_receipt['output_permutation']) for i in queries];out=[];probs=[((1,0,0,0),0) for _ in queries]
    # Equal canonical local circuits are the same tensor factor function.
    # Group exact tuples (not merely hashes) and combine all unique local
    # queries. This avoids repeated executions for identical components.
    groups={};projected=[]
    for i,f in enumerate(factors):
        qs=[project_basis(x,f['wires']) for x in mapped];projected.append(qs)
        key=(len(f['wires']),tuple(f['gates'])) if share_identical else (i,)
        groups.setdefault(key,[]).append(i)
    results={};executions=[];cache_hits=0
    for key,ix in groups.items():
        f=factors[ix[0]];unique=list(dict.fromkeys(q for i in ix for q in projected[i]))
        # Equal structure can increase unique query count. At most 64 global
        # outputs x factors, so cap component cache queries to 4096.
        if len(unique)>4096:raise ValueError('factor query cache cap')
        structure=(tuple(range(len(f['wires']))),tuple(f['gates']),'basis_probability_after_zero')
        missing=[q for q in unique if cache is None or (structure,q) not in cache];cache_hits+=len(unique)-len(missing)
        fresh={}
        if missing:
            r=execute_component(len(f['wires']),f['gates'],missing,path_branch_budget=path_branch_budget,frame_support_cap=frame_support_cap,dense_limit=dense_limit)
            if r['status']=='EXACT':
                fresh=dict(zip(missing,r['probabilities']))
                if cache is not None:
                    for q,v in fresh.items():
                        if len(cache)<_prepared._max_cache_entries:cache[(structure,q)]=(v,digest([_prepared._source,structure,q,v]))
        else:r={'status':'EXACT','backend':'cache','route_plan':None,'stats':{'exact_cached_queries':len(unique)},'ledger':[]}
        ex=len(executions);executions.append({'factor_indices':ix,'local_digest':digest(structure),'queries':unique,'executed_queries':missing,'result':r})
        if r['status']!='EXACT':return {'status':'BOUNDED_STOP','rewrite':rewrite_receipt,'certificate':certificate,'component_certificate':component_certificate,'factors':out,'executions':executions,'query_sha256':digest(spec)}
        lut={q:_prepared._cached_value(structure,q) if (structure,q) in cache else fresh[q] for q in unique} if cache is not None else fresh
        for i in ix:results[i]=(lut,r,ex)
    for i,f in enumerate(factors):
        qs=projected[i];lut,r,ex=results[i]
        out.append({**f,'queries':list(dict.fromkeys(qs)),'result':r if i==executions[ex]['factor_indices'][0] else {'status':'EXACT','backend':r['backend'],'shared_execution':ex,'stats':{'reused_exact_local_structure':True},'route_plan':r['route_plan'],'ledger':[]},'execution_index':ex})
        probs=[canonical_prob(ringmul(a[0],lut[q][0]),a[1]+lut[q][1]) for a,q in zip(probs,qs)]
    return {'status':'EXACT','rewrite':rewrite_receipt,'certificate':certificate,'component_certificate':component_certificate,'factors':out,'executions':executions,'probabilities':probs,'query_sha256':digest(spec),'backend_counts':dict(Counter(x['result']['backend'] for x in out)),'backend_execution_counts':dict(Counter(x['result']['backend'] for x in executions)),'identical_factor_reuses':len(factors)-len(executions),'local_exact_cache_hits':cache_hits,'max_factor_width':max(len(f['wires']) for f in factors)}


def execute(spec,*,path_branch_budget=100000,frame_support_cap=65536,dense_limit=12):
    """Independently admitted exact |0> basis probability portfolio."""
    return _execute(spec,path_branch_budget=path_branch_budget,frame_support_cap=frame_support_cap,dense_limit=dense_limit,share_identical=True)


def admit_source(n,gates):
    from apedp_dyn.vqc_rewrite_verifier import verify_rewrite,verify_components
    r=rewrite(n,gates);certificate=verify_rewrite(r);factors=components(n,r['selected']);fc=verify_components(n,r['selected'],factors)
    return r,certificate,factors,fc


class PreparedExactPortfolio:
    """Immutable admitted circuit snapshot, bounded per-circuit exact query cache.

    Cache key contains canonical local wire labels, exact gate tuples, query
    type and local queried bits. An answer is cached only after backend EXACT.
    Caller cannot supply a verifier override or reuse answers for another
    source or resource budget. Warm repeated query work is measured separately.
    """
    def __init__(self,n,circuit,*,path_branch_budget=100000,frame_support_cap=65536,dense_limit=12,max_cache_entries=65536):
        import json
        if type(max_cache_entries) is not int or not 1<=max_cache_entries<=262144:raise ValueError('cache cap')
        if type(path_branch_budget) is not int or not 1<=path_branch_budget<=1<<20 or type(frame_support_cap) is not int or not 1<=frame_support_cap<=1<<20 or type(dense_limit) is not int or not 1<=dense_limit<=16:raise ValueError('execution budgets')
        self._n=n;self._gates=tuple(validate(n,circuit));self._source=digest([n,self._gates]);self._budget=(path_branch_budget,frame_support_cap,dense_limit);self._cache={};self._max_cache_entries=max_cache_entries
        self._sealed=json.dumps(admit_source(n,self._gates),sort_keys=True,separators=(',',':')).encode();self._seal=__import__('hashlib').sha256(self._sealed).hexdigest()
    def _snapshot(self,n,g,p,f,d):
        import json
        if digest([n,g])!=self._source or (p,f,d)!=self._budget or __import__('hashlib').sha256(self._sealed).hexdigest()!=self._seal:raise ValueError('prepared snapshot binding')
        return (*json.loads(self._sealed),self._cache)
    def _cached_value(self,structure,q):
        value,tag=self._cache[(structure,q)]
        if tag!=digest([self._source,structure,q,value]) or canonical_prob(*value)!=value or not probability_in_unit_interval(value):raise ValueError('cached exact probability binding')
        return value
    def query(self,queries):
        if len(self._cache)>self._max_cache_entries: self._cache.clear()
        p,f,d=self._budget
        r=_execute({'n':self._n,'circuit':self._gates,'queries':{'basis_probabilities':queries}},path_branch_budget=p,frame_support_cap=f,dense_limit=d,_prepared=self)
        if len(self._cache)>self._max_cache_entries:self._cache.clear()
        return r


def main(argv=None):
    """User CLI: exact |0> basis probability or explicit bounded stop JSON."""
    import argparse,json
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--path-branch-budget',type=int,default=100000)
    parser.add_argument('--frame-support-cap',type=int,default=65536)
    parser.add_argument('--dense-limit',type=int,default=12)
    a=parser.parse_args(argv);spec=json.loads(a.input.read_text())
    result=execute(spec,path_branch_budget=a.path_branch_budget,frame_support_cap=a.frame_support_cap,dense_limit=a.dense_limit)
    result['ring_contract']='(a+b*zeta8+c*zeta8^2+d*zeta8^3)/2^exp, zeta8^4=-1; exact basis probabilities'
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('status','probabilities','backend_counts','backend_execution_counts','identical_factor_reuses','max_factor_width') if k in result},separators=(',',':')))
    return 0 if result['status']=='EXACT' else 2


if __name__=='__main__':
    raise SystemExit(main())

"""Exact coordinate constants benchmark with physical reversible map costs."""
import argparse,json,random,itertools,statistics,hashlib,time
from pathlib import Path
from collections import Counter,defaultdict
from scientia_x.quantum_phase_synthesis import _monomials,_restore,_direct
from prime_phase import rank,linear_perm,phase_hidden,weighted

def fib(n):
    a,b=1,1
    for _ in range(n):a,b=b,a+b
    return a

def valuation(x,n):return (x&-x).bit_length()-1 if x else n

def triangular(n,kind,r=None):
    vals={'mersenne':lambda j:(1<<j)-1,'fibonacci':lambda j:fib(j+2),
          'power3':lambda j:3**j,'triangular':lambda j:j*(j+1)//2}
    return tuple((1<<j)|(vals[kind](j)&((1<<j)-1)) for j in range(n))

def matched_triangular(rows,r):
    return tuple((1<<j)|sum(1<<k for k in r.sample(range(j),m.bit_count()-1)) for j,m in enumerate(rows))

def triangular_restore(rows):
    a=list(rows);g=[]
    if any((m>>j)!=1 for j,m in enumerate(a)):return None
    for j in range(len(a)-1,-1,-1):
        for k in range(j-1,-1,-1):
            if a[j]>>k&1:a[j]^=a[k];g.append(('CX',k,j))
    assert a==[1<<j for j in range(len(a))]
    return tuple(g)

def linear_map_circuit(rows):
    options=[_restore(rows)]
    b=triangular_restore(rows)
    if b is not None:options.append(b)
    return min(options,key=len)[::-1]

def odd_power(n,k):
    N=1<<n;pi=[]
    for x in range(N):
        v=valuation(x,n)
        pi.append(0 if x==0 else (pow(x>>v,k,1<<(n-v))<<v))
    assert sorted(pi)==list(range(N));return pi

def log_chart(n):
    """Odd unit ±5^k chart on each valuation stratum, exact small domain."""
    pi=[0]*(1<<n)
    for v in range(n):
        m=n-v;M=1<<m
        if m==1:pi[1<<v]=1<<v;continue
        for k in range(1<<max(0,m-2)):
            for sign in (0,1):
                u=((-1 if sign else 1)*pow(5,k,M))%M
                idx=2*k+sign
                pi[u<<v]=(2*idx+1)<<v
    assert sorted(pi)==list(range(1<<n));return pi

def maps(n):
    r=random.Random(92187+n);N=1<<n
    rows=[1<<j for j in range(n)]
    out=[('powers2_identity',0,linear_perm(rows),())]
    odd_even=tuple(1<<j for j in list(range(0,n,2))+list(range(1,n,2)))
    out.append(('odd_even_wire_order',0,linear_perm(odd_even),linear_map_circuit(odd_even)))
    for kind in ('mersenne','fibonacci','power3','triangular'):
        basis=triangular(n,kind);g=linear_map_circuit(basis)
        out.append((kind,0,linear_perm(basis),g))
        for rep in range(4):
            q=matched_triangular(basis,r)
            out.append((kind+'_weight_control',rep,linear_perm(q),linear_map_circuit(q)))
    for k in (3,5,7):out.append((f'odd_power{k}',0,odd_power(n,k),None))
    out.append(('odd_unit_log5',0,log_chart(n),None))
    # Match the nonlinear charts' valuation-preserving structure and
    # domain size. No target function is consulted.
    for rep in range(4):
        pi=list(range(N))
        for v in range(n):
            xs=[x for x in range(N) if valuation(x,n)==v];ys=xs.copy();r.shuffle(ys)
            for x,y in zip(xs,ys):pi[x]=y
        out.append(('valuation_random_control',rep,pi,None))
    return out

def and_compute(controls,ancilla_start):
    # Return gates computing conjunction to a clean ancilla, and its wire.
    c=tuple(controls)
    if len(c)<2:return (),c[0]
    g=[('CCX',c[0],c[1],ancilla_start)]
    for i in range(2,len(c)):g.append(('CCX',ancilla_start+i-2,c[i],ancilla_start+i-1))
    return tuple(g),ancilla_start+len(c)-2

def edge_swap(n,x,y):
    # Basis edge differing on one target. Negated controls explicitly X.
    t=(x^y).bit_length()-1;assert x^y==1<<t
    ctrl=[j for j in range(n) if j!=t];zero=[('X',j) for j in ctrl if not x>>j&1]
    if len(ctrl)==0:g=[('X',t)]
    elif len(ctrl)==1:g=[('CX',ctrl[0],t)]
    elif len(ctrl)==2:g=[('CCX',*ctrl,t)]
    else:
        pre,a=and_compute(ctrl[:-1],n);g=list(pre)+[('CCX',a,ctrl[-1],t)]+list(pre[::-1])
    return tuple(zero+g+zero[::-1])

def basis_swap(n,x,y):
    path=[x]
    for j in range(n):
        if (x^y)>>j&1:path.append(path[-1]^(1<<j))
    edges=[edge_swap(n,a,b) for a,b in zip(path,path[1:])]
    return tuple(g for seq in edges+edges[-2::-1] for g in seq)

def permutation_circuit(n,pi):
    seen=set();g=[]
    for x in range(1<<n):
        if x in seen:continue
        cyc=[];y=x
        while y not in seen:seen.add(y);cyc.append(y);y=pi[y]
        for y in cyc[1:]:g.extend(basis_swap(n,cyc[0],y))
    return tuple(g)

def emit_arbitrary(n,p):
    g=[]
    for m,c in sorted(p.items()):
        if not m:continue
        v=tuple(j for j in range(n) if m>>j&1);d=len(v)
        if d==1:g.append(('P8',v[0],c))
        elif d==2 and c==4:g.append(('CZ',*v))
        elif d==3 and c==4:g.append(('CCZ',*v))
        elif d==2 and c%2==0:
            a,b=v;k=c//2;g.extend((('P8',a,k),('P8',b,k),('CX',a,b),('P8',b,-k%8),('CX',a,b)))
        else:
            pre,a=and_compute(v,n);g.extend(pre+(('P8',a,c),)+pre[::-1])
    return tuple(g)

def evaluate(gates,x,phase=0):
    for op,*v in gates:
        if op=='X':x^=1<<v[0]
        elif op=='CX':x^=((x>>v[0])&1)<<v[1]
        elif op=='CCX':x^=int(bool(x>>v[0]&1 and x>>v[1]&1))<<v[2]
        elif op=='P8':phase+=v[1]*((x>>v[0])&1)
        elif op in ('CZ','CCZ'):
            if all(x>>j&1 for j in v):phase+=4
        else:raise ValueError('gate')
    return x,phase%8

def cost(n,gates):
    ready=defaultdict(int);T=ent=0;hi=n-1
    for op,*v in gates:
        w=v[:1] if op=='P8' else v;hi=max(hi,*w)
        d=1+max(ready[j] for j in w)
        for j in w:ready[j]=d
        if op in ('CCX','CCZ'):T+=7;ent+=6
        elif op=='P8':T+=v[1]&1
        elif op in ('CX','CZ'):ent+=1
    return {'native_gates':len(gates),'depth':max(ready.values(),default=0),'ancilla':max(0,hi+1-n),'T_proxy':T,'entangler_proxy':ent}

def digest(g):return hashlib.sha256(json.dumps(g,separators=(',',':')).encode()).hexdigest()

def compile_maps(n):
    out=[]
    for kind,rep,pi,g in maps(n):
        if g is None:g=permutation_circuit(n,pi)
        assert sorted(pi)==list(range(1<<n))
        for x,y in enumerate(pi):
            assert evaluate(g,x)==(y,0)
            assert evaluate(g[::-1],y)==(x,0)
        out.append((kind,rep,pi,g))
    return out

def transform(n,table,pi,g):
    q=[0]*(1<<n)
    for x,y in enumerate(pi):q[y]=table[x]
    p=_monomials(n,q);u=emit_arbitrary(n,p)
    # Exact composition certificate: map and inverse were exhaustively
    # validated once per chart; every phase circuit checked here.
    for x,y in enumerate(pi):
        assert evaluate(u,y,p.get(0,0))==(y,table[x])
    total=g+u+g[::-1]
    return {'terms':len(p)-(0 in p),'degree':max((m.bit_count() for m in p),default=0),
            'weighted_admitted':weighted(p),'mapping_cost':cost(n,g),'phase_cost':cost(n,u),
            'net_cost':cost(n,total),'phase_certificate_sha256':digest(u),'mapping_sha256':digest(g),
            'global_phase':p.get(0,0),'basis_checks':1<<n}

def fixtures(repo):
    for i,x in enumerate(json.load(open(repo/'results/quantum-phase-synthesis/r5-panel.json'))['rows']):
        yield {'id':f'r5-{i}','n':x['n'],'family':'actual_R5','table':x['source_phase_table'],'incumbent':x['cost']['gates']}
    for i,x in enumerate(json.load(open(repo/'results/quantum-sparse-phase/r6-panel.json'))['rows']):
        if x['n']<=8:yield {'id':f'r6-{i}','n':x['n'],'family':'actual_R6','table':phase_hidden(x['n'],x['hidden_features'],3),'incumbent':x['cost']['gates']}
    for n in (4,6,8):
        N=1<<n;r=random.Random(3881+n);pi=log_chart(n)
        F={fib(j) for j in range(30) if fib(j)<N}
        P={1<<j for j in range(n)}
        tasks=[('odd_even',[x&1 for x in range(N)]),('population_parity',[x.bit_count()&1 for x in range(N)]),
               ('valuation_mod8',[valuation(x,n)%8 for x in range(N)]),
               ('power2_indicator',[int(x in P) for x in range(N)]),
               ('fibonacci_indicator',[int(x in F) for x in range(N)]),
               ('odd_exponent5_log',[((pi[x]>>2)&7) if x&1 else 0 for x in range(N)]),
               ('modular_cube_residue',[pow(x,3,8) for x in range(N)]),
               ('popcount_mod8',[x.bit_count()%8 for x in range(N)])]
        for key,table in tasks:
            yield {'id':f'{key}-{n}','n':n,'family':key,'table':table}
            shuffle=table.copy();r.shuffle(shuffle)
            yield {'id':f'{key}-histogram-control-{n}','n':n,'family':'histogram_control','table':shuffle}
        # Positive chart-alignment, deliberately constructed and labelled.
        for key,p in [('mersenne_aligned',linear_perm(triangular(n,'mersenne'))),('log5_aligned',pi)]:
            yield {'id':f'{key}-{n}','n':n,'family':key,'table':[(3+(y&1)+4*int(y&7==7))%8 for y in p]}

def run(repo):
    cache={};rows=[];total=0;t=time.perf_counter();map_rows={}
    for f in fixtures(repo):
        n=f['n']
        if n not in cache:
            cache[n]=compile_maps(n)
            map_rows[n]=[{'mode':k,'rep':r,'gate_sha256':digest(g),'cost':cost(n,g)} for k,r,p,g in cache[n]]
        results=[]
        for kind,rep,pi,g in cache[n]:
            x=transform(n,f['table'],pi,g);x['mode']=kind;x['rep']=rep;results.append(x);total+=x['basis_checks']
        rows.append({**f,'results':results})
    return {'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':len(rows),'basis_phase_checks':total,
            'mapping_forward_inverse_basis_checks':sum(2*(1<<n)*len(m) for n,m in cache.items()),
            'maps':map_rows,'elapsed_s':time.perf_counter()-t,'rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(run(a.repo),indent=2)+'\n')

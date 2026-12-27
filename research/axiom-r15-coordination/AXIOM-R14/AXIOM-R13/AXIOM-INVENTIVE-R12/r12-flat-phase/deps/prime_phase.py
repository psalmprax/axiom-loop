"""Controlled exact prime-coordinate experiments; no external data/papers."""
import json,random,math,statistics,hashlib,time,argparse
from pathlib import Path
from collections import defaultdict,Counter
from scientia_x.quantum_phase_synthesis import _monomials,_direct,_restore,_score,basis_certificate

def primes(k):
    out=[];v=2
    while len(out)<k:
        if all(v%p for p in out if p*p<=v):out.append(v)
        v+=1
    return out

def rank(rows):
    b={}
    for m in rows:
        while m:
            j=m.bit_length()-1
            if j in b:m^=b[j]
            else:b[j]=m;break
    return len(b)

def prime_basis(n):
    rows=[]
    for p in primes(4*n+16):
        m=p% (1<<n)
        if rank(rows+[m])>len(rows):rows.append(m)
        if len(rows)==n:return tuple(rows)
    raise RuntimeError('prime basis')

def random_weight_basis(n,weights,rng):
    for _ in range(500):
        rows=[]
        for w in weights:
            candidates=[sum(1<<j for j in range(n) if m>>j&1) for m in range(1,1<<n) if m.bit_count()==w]
            candidates=[m for m in candidates if rank(rows+[m])>len(rows)]
            if not candidates:break
            rows.append(rng.choice(candidates))
        if len(rows)==n:return tuple(rows)
    raise RuntimeError('matched basis')

def linear_perm(rows):
    return [sum(((m&x).bit_count()&1)<<j for j,m in enumerate(rows)) for x in range(1<<len(rows))]

def perm_to_linear(pi,n):
    if pi[0]:return None
    cols=[pi[1<<i] for i in range(n)]
    if any(pi[x]!=_xor(cols[j] for j in range(n) if x>>j&1) for x in range(1<<n)):return None
    rows=tuple(sum(((cols[j]>>i)&1)<<j for j in range(n)) for i in range(n))
    return rows if rank(rows)==n else None

def _xor(xs):
    a=0
    for v in xs:a^=v
    return a

def maps(n):
    N=1<<n;r=random.Random(822347+n);pb=prime_basis(n);c=len(_restore(pb))
    out=[('identity',0,list(range(N))),('gray',0,[x^(x>>1) for x in range(N)]),
         ('prime_bitmask_basis',0,linear_perm(pb))]
    for j in range(8):
        out.append(('random_weight_matched_linear',j,linear_perm(random_weight_basis(n,[m.bit_count() for m in pb],r))))
        rows=[1<<i for i in range(n)]
        for _ in range(c):
            a,b=r.sample(range(n),2);rows[b]^=rows[a]
        out.append(('random_equal_step_linear',j,linear_perm(rows)))
    # Nonlinear prime ranking and controls, all bijections of same domain.
    ps=primes(N)
    order=sorted(range(N),key=lambda j:(ps[j]%N,ps[j]))
    pi=[0]*N
    for k,j in enumerate(order):pi[j]=k
    out.append(('prime_residue_rank',0,pi))
    for j in range(8):
        v=list(range(N));r.shuffle(v);out.append(('random_bijection',j,v))
    odd_primes=[p for p in ps if 1<p<N and p%2]
    p=min(odd_primes,key=lambda p:abs(p-math.sqrt(N)))
    out.append(('prime_odd_multiplier',0,[(p*x)%N for x in range(N)]))
    odds=[x for x in range(1,N,2) if x!=p and x.bit_count()==p.bit_count()]
    for j,a in enumerate(odds[:8]):
        out.append(('matched_odd_multiplier',j,[(a*x)%N for x in range(N)]))
    return out

def weighted(p):
    return all(m.bit_count()<=1 or m.bit_count()==2 and c%2==0 or m.bit_count()==3 and c==4 for m,c in p.items())

def transp_count(pi):
    seen=set();cycles=0
    for j in range(len(pi)):
        if j in seen:continue
        cycles+=1;x=j
        while x not in seen:seen.add(x);x=pi[x]
    return len(pi)-cycles

def transform(n,table,pi):
    N=1<<n
    assert sorted(pi)==list(range(N))
    q=[0]*N
    for x,y in enumerate(pi):q[y]=table[x]
    p=_monomials(n,q)
    # Independent exhaustive reconstruction of transformed function and
    # inverse coordinate interpretation, including global phase.
    assert all(sum(c for m,c in p.items() if pi[x]&m==m)%8==table[x] for x in range(N))
    h=Counter(m.bit_count() for m,c in p.items() if m)
    row={'terms':sum(h.values()),'degree':max(h,default=0),'degree_histogram':dict(h),'weighted_admissible':weighted(p),
         'permutation_transposition_lower_bound':transp_count(pi),'basis_checks':N}
    lin=perm_to_linear(pi,n)
    if lin is not None:
        restore=_restore(lin);forward=restore[::-1]
        # Check actual CNOT map equals chosen chart.
        for x,y in enumerate(pi):
            z=x
            for _,a,b in forward:z^=((z>>a)&1)<<b
            assert z==y
        row['coordinate_CX_overhead']=2*len(restore)
        if row['weighted_admissible']:
            gates=forward+_direct(p)+restore
            cert=basis_certificate(n,table,gates,p.get(0,0))
            row['native_cost']=_score(n,gates);row['certificate']=cert['basis_action_sha256']
    return row

def phase_hidden(n,features,off=0):
    return [(off+sum(c*((x&m).bit_count()&1) for m,c in features))%8 for x in range(1<<n)]

def fixtures(repo):
    r5=json.loads((repo/'results/quantum-phase-synthesis/r5-panel.json').read_text())
    for i,x in enumerate(r5['rows']):
        yield {'id':f'r5-{i}','n':x['n'],'family':'actual_r5_'+x['family'],'table':x['source_phase_table'],'incumbent_cost':x['cost']['gates']}
    r6=json.loads((repo/'results/quantum-sparse-phase/r6-panel.json').read_text())
    for i,x in enumerate(r6['rows']):
        if x['n']<=8:
            yield {'id':f'r6-{i}','n':x['n'],'family':'actual_r6_hidden','table':phase_hidden(x['n'],x['hidden_features'],3),'incumbent_cost':x['cost']['gates']}
    for n in (4,6,8):
        N=1<<n;ps=set(p for p in primes(N) if p<N);r=random.Random(672+n);p=min((p for p in ps if p>2),key=lambda p:abs(p-math.sqrt(N)))
        comp=min((x for x in range(4,N) if x%2 and x not in ps),key=lambda x:abs(x-p))
        prime_task=[int(x in ps) for x in range(N)]
        random_set=set(r.sample(range(N),len(ps)))
        for kind,table in [('prime_indicator',prime_task),('matched_random_indicator',[int(x in random_set) for x in range(N)]),
            ('prime_count_mod8',[sum(q<=x for q in ps)%8 for x in range(N)]),
            ('matched_random_count_mod8',[sum(q<=x for q in random_set)%8 for x in range(N)]),
            ('prime_residue_indicator',[int(x%p==0) for x in range(N)]),('composite_residue_indicator',[int(x%comp==0) for x in range(N)])]:
            yield {'id':f'{kind}-{n}','n':n,'family':kind,'table':table}
        # Positive controls: deliberately generated simple phase in fixed
        # prime chart and independently weight-matched random chart.
        pb=prime_basis(n);rb=random_weight_basis(n,[m.bit_count() for m in pb],r)
        for tag,chart in [('constructed_prime_chart',pb),('constructed_random_chart',rb)]:
            pi=linear_perm(chart);q=[(3+(y&1)+2*((y>>1)&1)+4*int(y&7==7))%8 for y in range(N)]
            yield {'id':f'{tag}-{n}','n':n,'family':tag,'table':[q[y] for y in pi]}

def run(repo):
    rows=[];t=time.perf_counter();total=0
    for f in fixtures(repo):
        table=f['table'];n=f['n'];results=[]
        for mode,seed,pi in maps(n):
            x=transform(n,table,pi);x['mode']=mode;x['rep']=seed;results.append(x);total+=x['basis_checks']
        rows.append({**f,'results':results})
    summary={}
    groups=defaultdict(list)
    for f in rows:
        ident=f['results'][0]
        for x in f['results']:
            groups[(f['family'],x['mode'])].append((f,x,ident))
    for (fam,mode),rr in groups.items():
        valid=[(f,x,b) for f,x,b in rr if 'native_cost' in x]
        gate=[x['native_cost']['gates'] for f,x,b in valid]
        summary.setdefault(fam,{})[mode]={'cases':len(rr),'median_terms':statistics.median(x['terms'] for _,x,_ in rr),
            'strict_support_wins':sum(x['terms']<b['terms'] for _,x,b in rr),'weighted_admitted':sum(x['weighted_admissible'] for _,x,_ in rr),
            'exact_linear_gate_count_cases':len(valid),'native_gate_sum':sum(gate),
            'strict_gate_wins_vs_identity':sum(x['native_cost']['gates']<b['native_cost']['gates'] for f,x,b in valid if 'native_cost' in b),
            'strict_gate_wins_vs_actual_incumbent':sum(x['native_cost']['gates']<f['incumbent_cost'] for f,x,b in valid if 'incumbent_cost' in f),
            'median_gate_ratio_vs_identity':statistics.median([x['native_cost']['gates']/max(1,b['native_cost']['gates']) for f,x,b in valid if 'native_cost' in b] or [0])}
    return {'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases':len(rows),'basis_checks':total,
            'elapsed_s':time.perf_counter()-t,'summary':summary,'rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(run(a.repo),indent=2)+'\n')

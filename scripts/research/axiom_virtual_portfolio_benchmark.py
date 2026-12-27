"""Frozen-source and held-out algorithm panel for exact adaptive basis queries.

All routing is hardware-independent and fixed before execution. Source archive
is the existing R4 portfolio, not newly inflated gate noise. Dense exact and
conventional complex128 references both shown; timings include compilation,
proof replay, all queried outputs. Structured large cases are exact only for
these workloads, not arbitrary 64-qubit statevector simulation.
"""
import argparse,gzip,hashlib,json,random,time,statistics,platform
from pathlib import Path
from axiom_loop.quantum.virtual_portfolio import execute,_execute,PreparedExactPortfolio,dense_exact,dense_numeric,amplitude_probability,probability_float,canonical_prob,ringmul,validate


def timed(fn,reps=3):
    times=[];result=None
    for _ in range(reps):
        t=time.perf_counter_ns();result=fn();times.append(time.perf_counter_ns()-t)
    return result,times


def source_cases(path):
    rows=json.load(gzip.open(path,'rt'));rng=random.Random(3102027)
    for r in rows:
        p=r['receipt']['problem'];n=p['qubits'];g=p['gates'];q=list(dict.fromkeys([0,(1<<n)-1]+[rng.randrange(1<<n) for _ in range(6)]))
        yield {'id':f'archived-r4-{r["case"]}','family':'archived-r4-source','spec':{'n':n,'circuit':g,'queries':{'basis_probabilities':q}}}


def algorithm_cases():
    rng=random.Random(89467123)
    def case(name,n,g,q,known=None,bounds=None):return {'id':name,'family':'heldout-algorithm','spec':{'n':n,'circuit':g,'queries':{'basis_probabilities':q}},'known':known,'bounds':bounds or {}}
    for n in (12,64,128):
        # GHZ with source routing swaps along the path; final reversal leaves
        # GHZ output invariant, but exact permutation still checked.
        g=[('H',0)]+[('CX',i,i+1) for i in range(n-1)]+[('SWAP',i,n-1-i) for i in range(n//2)]
        q=[0,(1<<n)-1,1,1<<(n-1)]
        yield case(f'routed-ghz-{n}',n,g,q,[((1,0,0,0),1),((1,0,0,0),1),((0,0,0,0),0),((0,0,0,0),0)])
        # Non-Clifford independent rotations form 2^n nonzero amplitudes,
        # while exact tensor product uses n one-wire factors. Known probability
        # p0=(2+sqrt(2))/4, p1=(2-sqrt(2))/4 per H T H.
        g=[gate for i in range(n) for gate in [('H',i),('T',i),('H',i)]];q=[0,(1<<n)-1,1,(1<<(n//2))-1]
        known=[]
        for x in q:
            p=((1,0,0,0),0)
            for i in range(n):c=(2,-1,0,1) if x>>i&1 else (2,1,0,-1);p=canonical_prob(ringmul(p[0],c),p[1]+2)
            known.append(p)
        yield case(f'product-rotation-{n}',n,g,q,known)
        # Connected final Clifford tail after independent magic preparation;
        # ordinary disjoint support decomposition sees one global factor.
        tail=[('CX',i,i+1) for i in range(n-1)];connected=g+tail;known=[]
        for x in q:
            y=x
            for _,a,b in reversed(tail):y^=((y>>a)&1)<<b
            p=((1,0,0,0),0)
            for i in range(n):c=(2,-1,0,1) if y>>i&1 else (2,1,0,-1);p=canonical_prob(ringmul(p[0],c),p[1]+2)
            known.append(p)
        yield case(f'connected-magic-tail-{n}',n,connected,q,known)
        # Connected graph state: every amplitude magnitude is 2^-n/2.
        g=[('H',i) for i in range(n)]+[('CZ',i,i+1) for i in range(n-1)]+[('CZ',i,i+4) for i in range(n-4)];q=[0,(1<<n)-1,rng.randrange(1<<n)]
        yield case(f'graph-state-{n}',n,g,q,[((1,0,0,0),n)]*len(q))
        # Entangled Clifford with many noncommuting basis changes. The
        # analytical answer is not asserted; cross independent path/frame
        # equality or small dense exact is required. Deep mixing will likely
        # defeat naive sparse/MPS representations, but no universal claim.
        g=[]
        for layer in range(12):
            g += [('H',i) for i in range(n)]+[('CX',i,i+1) for i in range(layer%2,n-1,2)]+[('S',i) for i in range(layer%3,n,3)]
            g += [('CX',i,i+4) for i in range(layer%4,n-4,4)]
        q=[0,(1<<n)-1,rng.randrange(1<<n)]
        yield case(f'connected-clifford-{n}',n,g,q)
    # Quantum parity check circuit for a 4-bit classical register with coherent
    # control and exact reversible arithmetic, no cryptanalytic objective.
    for n in (4,8):
        N=2*n+1;g=[('H',i) for i in range(n)]
        for i in range(n):g+= [('CX',i,n+i),('CCX',i,n+i,2*n)]
        q=[0,((1<<n)-1)|(((1<<n)-1)<<n)|((n&1)<<(2*n)),1, rng.randrange(1<<N)]
        # Copy + parity check: each allowed basis output probability 2^-n.
        known=[]
        for j in q:
            a=j&((1<<n)-1);b=(j>>n)&((1<<n)-1);c=j>>(2*n)
            known.append(((1,0,0,0),n) if a==b and c==(a.bit_count()&1) else ((0,0,0,0),0))
        yield case(f'coherent-parity-check-{n}',N,g,q,known)
    # Deliberately adversarial connected mixed circuits: capped actual work,
    # no dense fallback at width 24. Must state BOUNDED_STOP if neither route
    # completes, not make numerical or zero-output guesses.
    n=24;g=[]
    for layer in range(24):
        g += [('H',i) for i in range(n)]
        g += [('T' if rng.randrange(2) else 'TDG',i) for i in range(n)]
        g += [('CX',i,i+1) for i in range(layer%2,n-1,2)]
    yield case('hard-mixed-24',n,g,[0,rng.randrange(1<<n)],bounds={'path_branch_budget':8,'frame_support_cap':16,'dense_limit':12})


def cross_check(spec):
    """Independent exact path/frame whole-circuit diagnostic under tight bounds."""
    from scientia_x.quantum_path_discovery import compile_circuit
    from axiom_gtc.exact_frame_simulator import ExactFrameSimulator
    from axiom_loop.quantum.virtual_portfolio import frame_probability
    n=spec['n'];g=validate(n,spec['circuit']);q=spec['queries']['basis_probabilities'];out={}
    for name in ('path','frame'):
        try:
            if name=='path':
                obj=compile_circuit(n,g,term_budget=20000,max_paths=4096)
                r=[obj.amplitude(i,branch_budget=256) for i in q];p=[amplitude_probability(x.numerator,x.hadamards) for x in r]
            else:
                obj=ExactFrameSimulator(n,max_support=512,max_steps=20000)
                for op,*w in g:obj.gate(op,*w)
                p=[frame_probability(obj.basis_probability(i)) for i in q]
            out[name]={'status':'EXACT','probabilities':p}
        except (ValueError,RuntimeError,ArithmeticError) as e:out[name]={'status':'BOUNDED_STOP','reason':str(e)}
    return out


def study(path,reps=3):
    cases=list(source_cases(path))+list(algorithm_cases());rows=[]
    for c in cases:
        p=c['spec'];n=p['n'];g=p['circuit'];q=p['queries']['basis_probabilities'];bounds=c.get('bounds',{});r,tt=timed(lambda:execute(p,**bounds),reps)
        row={'id':c['id'],'family':c['family'],'qubits':n,'source_gates':len(g),'selected_gates':len(r['rewrite']['selected']),'rewrite':r['certificate'],'proof_components':r.get('component_certificate'),'queries':q,'source_id':r['query_sha256'],'status':r['status'],'portfolio_ns':tt,'known_reference':c.get('known'),'bounds':bounds}
        if r['status']=='EXACT':
            ps=r['probabilities'];row.update(probabilities=ps,backend_counts=r['backend_counts'],max_factor_width=r['max_factor_width'],identical_factor_reuses=r['identical_factor_reuses'],backend_execution_counts=r['backend_execution_counts'],factor_stats=[{'wires':x['wires'],'backend':x['result']['backend'],'stats':x['result']['stats'],'route_plan':x['result']['route_plan'],'ledger':x['result']['ledger']} for x in r['factors']],nonzero_queries=sum(any(x[0]) for x in ps))
            if r['identical_factor_reuses']:
                no_share,unshared=timed(lambda:_execute(p,**bounds,share_identical=False),reps);row['no_share_ns']=unshared;row['identical_reuse_speedup']=statistics.median(unshared)/statistics.median(tt)
                if no_share['probabilities']!=ps:raise ArithmeticError('component reuse mismatch')
            if c['family']=='heldout-algorithm':
                prep_times=[];cold_times=[];warm_times=[];hits=[]
                for _ in range(reps):
                    t=time.perf_counter_ns();obj=PreparedExactPortfolio(n,g,**bounds);prep_times.append(time.perf_counter_ns()-t)
                    t=time.perf_counter_ns();cold=obj.query(q);cold_times.append(time.perf_counter_ns()-t)
                    t=time.perf_counter_ns();warm=obj.query(q);warm_times.append(time.perf_counter_ns()-t)
                    if cold['probabilities']!=ps or warm['probabilities']!=ps:raise ArithmeticError('prepared cache mismatch')
                    hits.append(warm['local_exact_cache_hits'])
                row['prepared_cold_warm']={'prepare_ns':prep_times,'cold_query_ns':cold_times,'warm_same_queries_ns':warm_times,'warm_exact_hits':hits,'warm_vs_full_cold_speedup':statistics.median(tt)/statistics.median(warm_times),'scope':'same already admitted circuit and repeated local queried bits; no guarantee for new circuits or outputs'}
            if c.get('known') is not None and ps!=c['known']:raise ArithmeticError('analytic known answer mismatch: '+c['id'])
            if n<=12:
                def ex():v,h=dense_exact(n,g);return [amplitude_probability(v[j],h) for j in q]
                ref,dt=timed(ex,reps);row['dense_exact_ns']=dt
                if ref!=ps:raise ArithmeticError('dense exact mismatch: '+c['id'])
                row['dense_exact_match']=True;row['dense_exact_speedup']=statistics.median(dt)/statistics.median(tt)
            if n<=16:
                num,nt=timed(lambda:dense_numeric(n,g,q),reps);row['dense_numeric_ns']=nt;row['dense_numeric_speedup']=statistics.median(nt)/statistics.median(tt);row['max_numeric_error']=max(abs(a-probability_float(b)) for a,b in zip(num,ps))
                if row['max_numeric_error']>1e-10:raise ArithmeticError('numeric diagnostic mismatch')
            if n>12 and c.get('known') is None:
                checks=cross_check(p);row['cross_reference']=checks
                for method,ch in checks.items():
                    if ch['status']=='EXACT' and ch['probabilities']!=ps:raise ArithmeticError('exact cross mismatch: '+c['id'])
        else:row['bounded_ledger']=[x['result'] for x in r['executions'] if x['result']['status']!='EXACT']
        print(row['id'],row['status'],row.get('backend_counts'),row['source_gates'],row['selected_gates'],flush=True);rows.append(row)
    small=[x for x in rows if 'dense_exact_speedup' in x];numeric=[x for x in rows if 'dense_numeric_speedup' in x]
    return {'source_archive_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'scope':'exact basis-probability query on stated circuits; not arbitrary-state simulation or quantum advantage','cpu_model':next((x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name')),platform.processor()),'repetitions':reps,'timing_scope':'compile+proof replay+all requested outputs, single sequential thread; timings diagnostic, no route tuning','rows':rows,'summary':{'cases':len(rows),'exact':sum(x['status']=='EXACT' for x in rows),'bounded':sum(x['status']!='EXACT' for x in rows),'source_gates':sum(x['source_gates'] for x in rows),'selected_gates':sum(x['selected_gates'] for x in rows),'small_dense_exact_cases':len(small),'small_dense_exact_median_speedup':statistics.median(x['dense_exact_speedup'] for x in small),'small_dense_exact_wins':sum(x['dense_exact_speedup']>1 for x in small),'numeric_cases':len(numeric),'numeric_median_speedup':statistics.median(x['dense_numeric_speedup'] for x in numeric),'numeric_wins':sum(x['dense_numeric_speedup']>1 for x in numeric)}}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('source',type=Path);a.add_argument('output',type=Path);a.add_argument('--reps',type=int,default=3);p=a.parse_args();d=study(p.source,p.reps);p.output.write_text(json.dumps(d,indent=2,sort_keys=True)+'\n');print(d['summary'])

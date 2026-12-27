"""Generator-known sparse R6 diagnostic: exact change of coordinates only."""
import argparse,json,random,hashlib,time
from pathlib import Path
from prime_phase import primes
from scientia_x.quantum_sparse_phase import _route,_independent,_restore
from scientia_x.quantum_phase_synthesis import _score,_objective

def solve(rows,m):
    out=0
    for j in range(len(rows)-1,-1,-1):
        if m>>j&1:m^=rows[j];out|=1<<j
    assert m==0
    return out

def chart(n,kind,rng):
    ps=primes(n);prime_rows=[(1<<j)|(p&((1<<j)-1)) for j,p in enumerate(ps)]
    if kind=='identity':return tuple(1<<j for j in range(n))
    if kind=='gray':return tuple((1<<j)|(1<<(j-1) if j else 0) for j in range(n))
    if kind=='prime_triangular':return tuple(prime_rows)
    return tuple((1<<j)|sum(1<<i for i in rng.sample(range(j),prime_rows[j].bit_count()-1)) for j in range(n))

def run(repo):
    rows=[];r=random.Random(938812)
    for x in json.load(open(repo/'results/quantum-sparse-phase/r6-panel.json'))['rows']:
        if x['kind']!='connected-independent' or x['n']<=8:continue
        n=x['n'];fs=[tuple(v) for v in x['hidden_features']];res=[]
        for kind,count in [('identity',1),('gray',1),('prime_triangular',1),('random_weight_matched_triangular',8)]:
            for rep in range(count):
                basis=chart(n,kind,r)
                transformed=[(solve(basis,m),c) for m,c in fs]
                for (m,c),(v,d) in zip(fs,transformed):
                    a=0
                    for j in range(n):
                        if v>>j&1:a^=basis[j]
                    assert a==m and c==d
                inverse=_restore(basis);forward=inverse[::-1]
                ind=_independent(dict(transformed),2000000)
                shared,_=_route(n,transformed,2000000,2000000)
                g=min((forward+ind+inverse,forward+shared+inverse),key=lambda q:_objective(_score(n,q)))
                # Exact symbolic reverse-map check on each known parity;
                # no large truth table or fitting is performed.
                res.append({'kind':kind,'rep':rep,'transformed_total_parity_weight':sum(m.bit_count() for m,c in transformed),
                            'coordinate_CX_overhead':2*len(inverse),'cost':_score(n,g),'parity_equalities':len(fs)})
        rows.append({'n':n,'rank':x['rank'],'actual_r6_gates':x['cost']['gates'],'rows':res})
    return {'scope':'generator-known feature-coordinate diagnostic, not independent discovery or large truth-table experiment',
            'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(run(a.repo),indent=2)+'\n')

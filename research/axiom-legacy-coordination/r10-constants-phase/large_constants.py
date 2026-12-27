"""Generator-known actual R6 parity-feature mapping diagnostic at 32–128 wires."""
import argparse,json,random,hashlib
from pathlib import Path
from constants_phase import triangular,matched_triangular,linear_map_circuit,cost
from scientia_x.quantum_sparse_phase import _route,_independent
from scientia_x.quantum_phase_synthesis import _objective,_score

def solve(rows,m):
    out=0
    for j in range(len(rows)-1,-1,-1):
        if m>>j&1:m^=rows[j];out|=1<<j
    assert m==0;return out

def run(repo):
    rows=[];rng=random.Random(92187)
    for x in json.load(open(repo/'results/quantum-sparse-phase/r6-panel.json'))['rows']:
        if x['kind']!='connected-independent' or x['n']<=8:continue
        n=x['n'];fs=[tuple(v) for v in x['hidden_features']];res=[]
        seq=[('identity',0,tuple(1<<j for j in range(n)))]
        for kind in ('mersenne','fibonacci','power3','triangular'):
            q=triangular(n,kind);seq.append((kind,0,q))
            for rep in range(4):seq.append((kind+'_weight_control',rep,matched_triangular(q,rng)))
        for kind,rep,basis in seq:
            fs2=[(solve(basis,m),c) for m,c in fs]
            for (m,c),(a,d) in zip(fs,fs2):
                back=0
                for j in range(n):
                    if a>>j&1:back^=basis[j]
                assert back==m and c==d
            g=linear_map_circuit(basis)
            ind=_independent(dict(fs2),2000000);shared,_=_route(n,fs2,2000000,2000000)
            full=min((g+ind+g[::-1],g+shared+g[::-1]),key=lambda q:_objective(_score(n,q)))
            res.append({'kind':kind,'rep':rep,'parity_weight':sum(m.bit_count() for m,c in fs2),'cost':cost(n,full),
                        'map_inverse_CX':2*len(g),'exact_parity_equalities':len(fs)})
        rows.append({'n':n,'rank':x['rank'],'actual_R6_gates':x['cost']['gates'],'rows':res})
    return {'scope':'generator-known feature-coordinate diagnostic, exact linear equalities; no dense large tables or independent feature discovery',
            'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'rows':rows}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('repo',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.write_text(json.dumps(run(a.repo),indent=2)+'\n')

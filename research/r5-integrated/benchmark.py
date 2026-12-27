"""Fresh composition on mixed reversible + phase + interference circuits."""
from __future__ import annotations
import sys,json,time,random,hashlib
from pathlib import Path
from monomial_compiler import compile_against_r4,action,MONO,validated
from oracle import run, amplitude, probability, pauli, phase, mul
from axiom_gtc.exact_multiaxis_chart import MultiaxisChartSimulator
from axiom_gtc.exact_factored_batch_readout import FactoredBatchFrameSimulator
HERE=Path(__file__).parent
def build_phase(n,rng):
    # Independent parity rotations, nontrivial random feature masks.
    g=[]
    for i in range(10):
        wires=rng.sample(range(n),rng.randint(2,min(n,4)))
        chain=[('CX',q,wires[-1]) for q in wires[:-1]]
        g+=chain+[(rng.choice(('T','TDG','S','Z')),wires[-1])]+chain[::-1]
    return g
def fixtures():
    seed=394392; rng=random.Random(seed)
    rev=json.loads((HERE.parent/'r5-independent/synthesis-fixtures.json').read_text())['reversible']
    small=[]
    by_n={}
    for c in rev:
        if c['family']=='affine_conjugated_commuting_quadratic' and c['n']<=8:by_n.setdefault(c['n'],c)
    for n,c in sorted(by_n.items()):
        g=[('H',i) for i in range(n)]+build_phase(n,rng)+[tuple(x) for x in c['source']]+[('H',rng.randrange(n)),('Y',0),('X',0),('H',0)]
        small.append({'name':f'mixed-{n}', 'n':n,'gates':g,'generator':'independent parity gates and sealed reversible fixture'})
    # Previously unsupported mixed nonlinear phase placement; no silent approximation.
    small.append({'name':'unsupported','n':4,'gates':[('H',0),('CCX',0,1,2),('T',2),('CCX',0,1,2),('H',2)]})
    small.append({'name':'optimal','n':4,'gates':[('H',0),('T',0),('CX',0,1),('H',1)]})
    big=[]
    c=by_n[max(by_n)];w=c['n'];g0=build_phase(w,rng)+[tuple(x) for x in c['source']]
    for n in (64,128):
        g=[]
        for start in range(0,n-w+1,w):
            g+=[('H',q) for q in range(start,start+w)]
            g+=[(op,*(start+q for q in qs)) for op,*qs in g0]
            if start:g+=[('H',start),('CX',start-1,start),('H',start)]
        big.append({'name':f'connected-{n}','n':n,'gates':g,'generator':'inter-register entangling links and exact local segments'})
    return small,big
def independent_full(n,source,res):
    # Raw full amplitudes with explicit global phase, independent integer ring.
    counts=0
    for initial in [0,(1<<n)-1,((1<<n)//3)]:
        a,d=run(n,source,initial);b,e=run(n,res['gates'],initial)
        # comparison as cross multiplied exact coefficients (no floats).
        b=[mul(v,phase(res['global_phase'])) for v in b]
        for x,y in zip(a,b):
            assert tuple(v<<e for v in x)==tuple(v<<d for v in y)
            counts+=1
    # Actual new simulator and frozen R4 on original circuit, independent witness.
    s0=FactoredBatchFrameSimulator(n,max_support=65536);s0.run(source)
    s1=MultiaxisChartSimulator(n,max_support=65536);s1.run(res['gates'])
    reference=run(n,source);indices=list(range(1<<n))
    assert [v.json() for v in s0.basis_probabilities(indices)]==[probability(reference,i) for i in indices]
    assert [v.json() for v in s1.basis_probabilities(indices)]==[probability(reference,i) for i in indices]
    for q in range(n):
        for op in ('X','Y','Z'):
            label='I'*q+op+'I'*(n-q-1);x=(1<<q) if op in 'XY' else 0;z=(1<<q) if op in 'YZ' else 0
            assert s1.pauli_expectation(x,z).json()==pauli(reference,label)
    return dict(raw_amplitude_checks=counts,probability_checks=2*len(indices),pauli_checks=3*n)
def main():
    small,big=fixtures();path=HERE/'fixtures.json';path.write_text(json.dumps(small+big,indent=2)+'\n');rows=[]
    for c in small+big:
        n=c['n'];start=time.perf_counter();res=compile_against_r4(n,c['gates']);t=time.perf_counter()-start
        row={'name':c['name'],'n':n,'original':res['source_original_metrics'],'baseline_name':res['baseline_name'],'baseline':res['baseline'],'selected':res['selected'],'global_phase':res['global_phase'],'blocks':len(res['blocks']),'local_basis_checks':sum(x['checked'] for x in res['blocks']),'improved_blocks':sum(x['status']=='improved' for x in res['blocks']),'cache_hits':sum(x['cache_hit'] for x in res['blocks']),'compile_s':t,'admitted':res['admitted']}
        if n<=8:row.update(independent_full(n,c['gates'],res))
        else:
            # Big circuit equivalence follows compositional local certificate replay,
            # not a full state vector or actual arbitrary connected simulation.
            row['global_state_simulated']=False
        rows.append(row);(HERE/(c['name']+'.receipt.json')).write_text(json.dumps(res,indent=2)+'\n');print(row,flush=True)
    (HERE/'results.json').write_text(json.dumps({'fixtures_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'rows':rows},indent=2)+'\n')
if __name__=='__main__':main()

"""Explicit emitted circuits and independent R4 exact-ring replay."""
import json,hashlib
from pathlib import Path
from constants_phase import compile_maps,emit_arbitrary,cost
from scientia_x.quantum_phase_synthesis import _monomials
from scientia_x.quantum_path_discovery import compile_circuit,rmul,zeta,scale

def run(root):
    d=json.loads((root/'receipt.json').read_text());rows=[]
    for fid,mode in [('r5-3','odd_unit_log5'),('power2_indicator-4','mersenne'),('fibonacci_indicator-4','triangular'),('population_parity-8','mersenne')]:
        f=next(x for x in d['rows'] if x['id']==fid);n=f['n'];table=f['table']
        _,_,pi,g=next(x for x in compile_maps(n) if x[0]==mode)
        y=[0]*(1<<n)
        for x,v in enumerate(pi):y[v]=table[x]
        p=_monomials(n,y);u=emit_arbitrary(n,p);full=g+u+g[::-1]
        k=cost(n,full);w=n+k['ancilla']
        c=compile_circuit(w,[('H',j) for j in range(n)]+list(full),term_budget=500000,max_paths=2048)
        for x,e in enumerate(table):
            a=c.amplitude(x,branch_budget=100000)
            assert a.hadamards>=n and (a.hadamards-n)%2==0
            assert rmul(a.numerator,zeta(p.get(0,0)))==scale(zeta(e),1<<((a.hadamards-n)//2))
        rows.append({'id':fid,'chart':mode,'n':n,'width_with_ancillas':w,'global_phase':p.get(0,0),'actual_gates':full,
                     'cost':k,'exact_R4_amplitude_checks':1<<n})
    return rows
if __name__=='__main__':
    root=Path(__file__).parent
    q=run(root);(root/'examples.json').write_text(json.dumps({'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'rows':q},indent=2)+'\n')
    print([(x['id'],x['exact_R4_amplitude_checks']) for x in q])

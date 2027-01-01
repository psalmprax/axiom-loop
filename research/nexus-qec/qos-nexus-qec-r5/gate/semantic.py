"""Independent raw measurements and signed logical Pauli conjugation."""
from bell import *
def verify():
 rows=[]
 for d in (3,5):
    coords,data,anc,xs,layers,log=patch(d);off=max(coords)+1;n=2*off
    g=stim.Circuit();g.append('CX',[z for q in data for z in (q,q+off)])
    tab=stim.Tableau.from_circuit(g);n=len(tab)
    def pauli(j,b):
        p=stim.PauliString(n)
        for q in log[b]:p[q+j*off]=1 if b=='x' else 3
        return p
    xc,xt,zc,zt=pauli(0,'x'),pauli(1,'x'),pauli(0,'z'),pauli(1,'z')
    assert tab(xc)==xc*xt and tab(xt)==xt and tab(zc)==zc and tab(zt)==zc*zt
    for b in 'xz':
        for direct in (False,True):
            c=build(d,b,direct);s=c.compile_sampler(seed=20270104230000+d*100+(b=='z')*10+direct)
            vals=s.sample(2048);final=vals[:,-2*len(data):];qidx={q:i for i,q in enumerate(data)}
            a=np.logical_xor.reduce(final[:,[qidx[q] for q in log[b]]],axis=1)
            z=np.logical_xor.reduce(final[:,[len(data)+qidx[q] for q in log[b]]],axis=1)
            assert np.array_equal(a,z) and 800<int(a.sum())<1248
            rows.append(dict(d=d,basis=b,direct=direct,raw_shots=2048,correlation_failures=int(np.sum(a!=z)),marginal_ones=int(a.sum()),logical_pauli_conjugation=True,tableau_sha256=h(tab),raw_sha256=hashlib.sha256(vals.tobytes()).hexdigest()))
 return rows
if __name__=='__main__':print(json.dumps(verify(),indent=2))

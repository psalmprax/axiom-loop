from oracle import dense
from axiom_gtc.exact_quadratic_magic import QuadraticMagicSimulator
import numpy as np, random, json
r=random.Random(2861925)
maxerr=0; count=0; cases=0; maxnorm=0
for i in range(24):
    n=4+i%4; gates=[]
    for j in range(28+i%5):
        op=r.choice(['H','H','T','TDG','S','SDG','X','Y','Z','CX','CX','CZ','CCZ','CCX','SWAP'])
        ar=3 if op in ('CCZ','CCX') else 2 if op in ('CX','CZ','SWAP') else 1
        gates.append(tuple([op]+r.sample(range(n),ar)))
    initial=r.randrange(1<<n)
    expected=dense(n,gates,initial)
    sim=QuadraticMagicSimulator(n,gates,initial=initial)
    got=np.array([complex(x) for x in sim.basis_amplitudes(list(range(1<<n)))])
    maxerr=max(maxerr,float(np.max(np.abs(got-expected))))
    maxnorm=max(maxnorm,abs(float(np.vdot(got,got).real)-1))
    count+=len(got);cases+=1
# Exact phase-sensitive reverse control
n=5;gates=[('H',0),('T',0),('CX',0,1),('H',1),('CZ',1,3),('T',3),('CCZ',0,1,3),('SWAP',0,4)]
inv={'T':'TDG','TDG':'T','S':'SDG','SDG':'S'}
both=gates+[tuple([inv.get(g[0],g[0]),*g[1:]]) for g in gates[::-1]]
for j in range(1<<n):
    sim=QuadraticMagicSimulator(n,both,initial=j)
    got=np.array([complex(x) for x in sim.basis_amplitudes(list(range(1<<n)))])
    assert np.max(np.abs(got-np.eye(1<<n)[j]))<1e-14
assert maxerr<1e-12
print(json.dumps({'random_cases':cases,'random_amplitudes':count,'max_complex_error':maxerr,'max_norm_error':maxnorm,'inverse_basis_cases':1<<n,'inverse_amplitude_checks':(1<<n)**2},indent=2))

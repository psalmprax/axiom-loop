"""Independent small full-unitary/entangled-reference and mixed-state oracle.

Construct gate matrices independently of ANF, path/certificate engines. No
claim for arbitrary 100K/10M dense execution.
"""
import numpy as np
from itertools import product

def unitary(c):
    n=c['qubits'];d=1<<n;u=np.eye(d,dtype=complex)
    for name,*qs in c['gates']:
        if len(set(qs))!=len(qs)or any(not 0<=q<n for q in qs):raise ValueError('bad wires')
        g=np.zeros((d,d),complex)
        for j in range(d):
            bits=[(j>>q)&1 for q in qs];p=1
            if name in ('I','Z','S','SDG','T','TDG','CZ','CCZ'):
                phase={'I':1,'Z':-1,'S':1j,'SDG':-1j,'T':np.exp(1j*np.pi/4),'TDG':np.exp(-1j*np.pi/4),'CZ':-1,'CCZ':-1}[name]
                if all(bits):p=phase
                g[j,j]=p
            elif name=='H':
                g[j&~(1<<qs[0]),j]=1/np.sqrt(2);g[j|(1<<qs[0]),j]=((-1)**bits[0])/np.sqrt(2)
            elif name in ('X','Y','CX','CCX','SWAP'):
                if name=='SWAP':target=j^((1<<qs[0])|(1<<qs[1])) if bits[0]!=bits[1] else j
                else:
                    target=j^(1<<qs[-1])if all(bits[:-1])else j
                    if name=='Y':p=1j*(-1)**bits[0]
                g[target,j]=p
            else:raise ValueError('unsupported independent gate')
        u=g@u
    return u

def equivalent(a,b,seed=20261231162701):
    if a['qubits']!=b['qubits']or a['measure']!=b['measure']:return dict(equal=False,metadata_mismatch=True)
    u,v=unitary(a),unitary(b);d=len(u)
    # Maximally entangled reference Choi pure state; full rank mixed density.
    rng=np.random.default_rng(seed)
    q=rng.normal(size=(d*2,d*2))+1j*rng.normal(size=(d*2,d*2))
    rho=q@q.conj().T;rho/=np.trace(rho)
    U=np.kron(u,np.eye(2));V=np.kron(v,np.eye(2))
    mixed=float(np.max(np.abs(U@rho@U.conj().T-V@rho@V.conj().T)))
    ch1=u.ravel()/np.sqrt(d);ch2=v.ravel()/np.sqrt(d)
    choi=float(np.max(np.abs(np.outer(ch1,ch1.conj())-np.outer(ch2,ch2.conj()))))
    maximum=float(np.max(np.abs(u-v)))
    return dict(equal=maximum<1e-12,unitary_max=maximum,entangled_choi_max=choi,mixed_reference_max=mixed,amplitudes=d*d,choi_matrix_entries=d**4,mixed_matrix_entries=(2*d)**2)
def circuit(n,g,measure=None):
    return {'version':'qos.circuit.v1','qubits':n,'gates':g,'measure':list(range(n))if measure is None else measure}

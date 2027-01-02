"""Enumerate noiseless and fault-transparent Pauli-frame decoders for code 6."""
from itertools import product
import numpy as np
from flux import LINE

I = np.eye(2)
X = I[::-1]
Z = np.diag([1.,-1.])
H = np.array([[1.,1.],[1.,-1.]])/np.sqrt(2)
BASES = {'X':H,'Y':np.diag([1,1j])@H,'Z':I}
FRAMES = [I,Z,X,X@Z]
V = np.zeros((8,2))
for x in range(8):
    a,b,c = x&1,x>>1&1,x>>2
    V[x,a^b^c] = np.sqrt((3 if b==c else 1)/8)


def propagate(path,faults):
    v = V.copy()
    for (a,b),fault in zip(path,faults):
        x = np.arange(8)
        v = v[x^(((x>>a)&1)<<b)]
        if fault:
            v = v*(1-2*(((x>>a)^(x>>b))&1))[:,None]
    return v


def branches(path,bases,faults):
    v = propagate(path,faults).reshape(2,4,2)
    u = np.kron(BASES[bases[1]],BASES[bases[0]])
    return np.einsum('sr,csj->rcj',u.conj(),v)


def possible(path,bases,all_faults):
    # A corrected branch must be proportional to identity, including zero.
    choices = [set(range(4)) for _ in range(4)]
    for faults in product(range(2 if all_faults else 1),repeat=len(path)):
        for i,k in enumerate(branches(path,bases,faults)):
            for f in list(choices[i]):
                m = FRAMES[f]@k
                if np.max(np.abs(m-I*np.trace(m)/2))>1e-12:
                    choices[i].remove(f)
            if not choices[i]:
                return None
    return tuple(min(s) for s in choices)


def audit():
    for length in range(3):
        tests = [(path,bases) for path in product(LINE,repeat=length)
                 for bases in product(BASES,repeat=2)]
        counts = [sum(possible(*t,mode) is not None for t in tests) for mode in (False,True)]
        print(length,len(tests),counts)
        assert counts==([0,0],[2,0],[8,1])[length]
    path = ((0,1),(1,2))
    assert possible(path,'XX',True)==(0,1,1,0)
    # Naive discard leaves nonidentical environment states for the two words.
    v = propagate(path,(0,0)).reshape(2,4,2)
    visibility = v[0,:,0]@v[1,:,1]
    assert abs(visibility-np.sqrt(3)/2)<1e-12
    print('discard worst fidelity',(1+visibility)/2)


if __name__=='__main__':
    audit()

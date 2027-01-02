"""Check the line construction on coherent, correlated joint phase errors."""
import numpy as np


def audit(n,rng):
    size = 1<<(n-1)
    aux = rng.normal(size=size)+1j*rng.normal(size=size)
    aux /= np.linalg.norm(aux)
    # Columns are images of logical zero and one.
    w = np.zeros((2*size,2),complex)
    for x in range(size):
        for j in (0,1):
            w[2*x+(j^(x.bit_count()%2)),j] = aux[x]
    ids = np.arange(2*size)
    errors = rng.uniform(-np.pi,np.pi,size)
    # Arbitrary joint phase function of all post-CX ZZ signs.
    history = np.zeros(2*size,dtype=int)
    for i in range(n-1):
        perm = ids^(((ids>>i)&1)<<(i+1))
        w = w[perm]
        history = history[perm] | ((((ids>>i)^(ids>>(i+1)))&1)<<i)
    w *= np.exp(1j*errors[history,None])
    for i in range(n-1):
        w = (w*(1-2*((ids>>i)&1))[:,None]+w[ids^(1<<i)])/np.sqrt(2)
    branches = w.reshape(2,size,2).transpose(1,0,2).copy()
    for i in range(size):
        branches[i,1]*=(-1)**i.bit_count()
    alpha = np.trace(branches,axis1=1,axis2=2)/2
    assert np.max(abs(branches-alpha[:,None,None]*np.eye(2)))<1e-12
    assert abs(np.linalg.norm(alpha)-1)<1e-12
    return size


if __name__=='__main__':
    rng = np.random.default_rng(501)
    print(sum(audit(n,rng) for n in range(2,13) for _ in range(5)),'branches')

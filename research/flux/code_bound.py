"""Numerical lower and upper bounds on worst pure joint-state fidelity.
Uses a logical density matrix to allow arbitrary purifying reference systems.
"""
import numpy as np


def bounds(sig,encoding,rho,p):
    n = len(sig.rows)
    if n>10 or not 0<p<.5:
        raise ValueError('width or noise')
    u = np.asarray(encoding,dtype=complex)
    x = np.asarray(rho,dtype=complex)
    if u.ndim!=2 or u.shape[0]!=1<<n or not 1<=u.shape[1]<=u.shape[0]:
        raise ValueError('encoding shape')
    d = u.shape[1]
    if x.shape!=(d,d) or not np.isfinite(u).all() or not np.isfinite(x).all():
        raise ValueError('input')
    close = lambda a,b: np.allclose(a,b,rtol=0,atol=1e-12)
    if not close(u.conj().T@u,np.eye(d)):
        raise ValueError('encoding is not isometric')
    if not close(x,x.conj().T) or not close(np.trace(x),1) or np.linalg.eigvalsh(x)[0]<-1e-12:
        raise ValueError('invalid density matrix')
    q = np.sum((u@x)*u.conj(),axis=1).real
    weights = (1-2*p)**np.array((0,)+sig.spectrum())
    ids = np.arange(len(q))
    kq = weights[ids[:,None]^ids]@q
    value = float(q@kq)
    h = u.conj().T@(kq[:,None]*u)
    lower = 2*np.linalg.eigvalsh(h)[0]-value
    return float(lower),value


if __name__=='__main__':
    from code_order import P,Q,parse,probabilities,parity
    for m in (3,6):
        u = np.zeros((8,2))
        for i,v in enumerate(probabilities(m)):
            u[i,parity(i)] = np.sqrt(2*float(v))
        for code in (P,Q):
            expected = .982575 if (code==P)==(m==3) else .9801
            lo,hi = bounds(parse(code),u,np.eye(2)/2,.01)
            np.testing.assert_allclose([lo,hi],expected,atol=1e-12,rtol=0)
            for x in (np.diag([1,0]),np.array([[.5,.5j],[-.5j,.5]])):
                lo,hi = bounds(parse(code),u,x,.01)
                assert lo-1e-12<=expected<=hi+1e-12
            print(m,code,expected)

"""Exact two-band evolution for equal superpositions of two basis words."""
from math import exp, isfinite
import numpy as np
from timed import indices, schedule, validate


def losses(params,t2,cal,entry,late,probes,zz=0.,leak=0.):
    """Probes are logical (word, distinct word, phase in radians).
    ZZ is a joint random Z on both CX wires. Leakage exits to an erasure flag.
    Returns pre-measurement infidelity relative to ideal logical CX output.
    """
    validate(params)
    n = len(params)
    if len(t2)!=n or any(not isfinite(t) or not 0<t<=2*p[0] for t,p in zip(t2,params)):
        raise ValueError('T2 must be positive and at most twice T1')
    if not (0<=zz<=1 and 0<=leak<=1):
        raise ValueError('invalid channel')
    layout,ops = entry
    if sorted(layout)!=list(range(n)) or not probes:
        raise ValueError('layout or probes')
    def physical(w):
        if type(w) is not int or not 0<=w<1<<n:
            raise ValueError('word')
        return sum(((w>>i)&1)<<j for i,j in enumerate(layout))
    lo = np.array([physical(a) for a,b,z in probes])
    hi = np.array([physical(b) for a,b,z in probes])
    phase = np.exp(1j*np.array([z for a,b,z in probes]))
    if (lo==hi).any() or not np.isfinite(phase).all():
        raise ValueError('probe')
    x,pairs = indices(n)
    ix = np.arange(len(probes))
    p = np.zeros((1<<n,len(probes)))
    p[lo,ix] = p[hi,ix] = .5
    # h[x,k] = rho[x,x XOR (lo[k] XOR hi[k])]. Other bands stay zero.
    h = np.zeros_like(p,dtype=complex)
    h[lo,ix],h[hi,ix] = .5*phase.conj(),.5*phase
    for op,a,b in schedule(n,ops,cal,late)[0]:
        if op=='idle':
            low,high = pairs[a]
            gamma = 1-exp(-b/(1000*params[a][0]))
            delta = p[high]*gamma
            p[low]+=delta
            p[high]-=delta
            diff = ((lo^hi)&(1<<a))!=0
            keep = np.where(diff,exp(-b/(1000*t2[a])),1.)
            delta = h[high]*(gamma*(~diff))
            h[low]+=delta
            h[high]-=delta
            h*=keep
        else:
            u,v = 1<<a,1<<b
            perm = x^(((x>>a)&1)<<b)
            lo,hi = perm[lo],perm[hi]
            p,h = p[perm],h[perm]
            mix = cal[a,b][0]*4/3
            def average(arr):
                return (arr+arr[x^u]+arr[x^v]+arr[x^u^v])*.25
            p = (1-mix)*p+mix*average(p)
            mask = lo^hi
            h = (1-mix)*h+mix*average(h)*((mask&(u|v))==0)
            h*=1-2*zz*(((mask&u)!=0)^((mask&v)!=0))
    fidelity = .5*(p[lo,ix]+p[hi,ix])+(phase*h[lo,ix]).real
    if not np.allclose(p.sum(axis=0),1) or not np.all((fidelity>=-1e-10)&(fidelity<=1+1e-10)):
        raise ArithmeticError('population or fidelity')
    return 1-fidelity*(1-leak)**len(ops)

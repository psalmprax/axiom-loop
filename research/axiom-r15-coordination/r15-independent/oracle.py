"""Dense reference independent of all AXIOM compilation and tensor libraries."""
import numpy as np
from math import sqrt,pi
def dense(n,gates,initial=0):
    """Little-endian physical wires. Return exact-convention complex amplitudes."""
    if n>16:raise ValueError("dense oracle capped")
    d=1<<n
    v=np.zeros(d,complex);v[initial]=1
    idx=np.arange(d,dtype=np.int64)
    for gate in gates:
        op,*a=gate
        op=op.upper()
        if op=='H':
            q=a[0]; j=idx[(idx>>q)&1==0]; k=j|(1<<q)
            x=v[j].copy();y=v[k].copy()
            v[j]=(x+y)/sqrt(2);v[k]=(x-y)/sqrt(2)
        elif op in ('T','TDG','S','SDG','Z','P8'):
            q=a[0]; k={'T':1,'TDG':-1,'S':2,'SDG':-2,'Z':4,'P8':a[1] if len(a)>1 else 1}[op]
            v[(idx>>q)&1==1]*=np.exp(1j*pi*k/4)
        elif op=='X':v=v[idx^(1<<a[0])]
        elif op=='Y':
            q=a[0];v=1j*np.where(((idx>>q)&1)==0,-1,1)*v[idx^(1<<q)]
        elif op in ('CX','CNOT'):
            c,t=a;v=v[idx^(((idx>>c)&1)<<t)]
        elif op=='CZ':
            c,t=a;v[(((idx>>c)&(idx>>t))&1)==1]*=-1
        elif op=='CCZ':
            c,b,t=a;v[(((idx>>c)&(idx>>b)&(idx>>t))&1)==1]*=-1
        elif op=='SWAP':
            c,t=a;z=((idx>>c)^(idx>>t))&1;v=v[idx^(z<<c)^(z<<t)]
        elif op in ('CCX','TOFFOLI'):
            c,b,t=a;v=v[idx^(((idx>>c)&(idx>>b)&1)<<t)]
        else:raise ValueError(gate)
    return v
if __name__=='__main__':
    a=dense(2,[('H',0),('CX',0,1),('T',1)])
    assert np.max(np.abs(a-np.array([1,0,0,np.exp(1j*pi/4)])/sqrt(2)))<1e-14
    r=dense(1,[('H',0),('T',0),('H',0),('H',0),('TDG',0),('H',0)])
    assert np.max(np.abs(r-[1,0]))<1e-14
    print('Independent convention tests pass.')

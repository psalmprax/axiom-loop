"""Independent gate-matrix/channel replay with an entangled reference."""
import numpy as np,json
from pathlib import Path
P=Path(__file__).resolve().parent
def perm(control,target,N=5):
    m=np.zeros((1<<N,1<<N),complex)
    for j in range(1<<N):m[j^((int(all(j>>q&1 for q in control)))<<target),j]=1
    return m
def run():
    # Build actual full 32x32 gate matrices. Wire t is bit4, logical a,b,c,y are 0..3.
    compute=perm((0,1),4); use=perm((4,2),3)
    h=np.kron(np.array([[1,1],[1,-1]],complex)/np.sqrt(2),np.eye(16))
    baseline=compute@use@compute
    raw=h@use@compute
    k=[]
    Pm=[]
    for m in (0,1):
        pm=raw[m*16:(m+1)*16,:]
        d=np.diag([(-1)**(m*(j&1)*(j>>1&1))for j in range(16)])
        Pm.append(pm);k.append(d@pm)
    u=baseline[:16,:16]
    assert np.max(np.abs(baseline[16:,:16]))==0
    assert max(np.max(np.abs(x[:,:16]-u/np.sqrt(2)))for x in k)<1e-14
    assert np.max(np.abs(sum(x.conj().T@x for x in k)-np.eye(32)))<1e-14
    # Choi maximally entangled reference, with t=0. Each corrected branch
    # has exactly the desired Choi state up to common sqrt(2) normalization.
    choi=np.eye(16)/4
    want=u@choi
    true=sum(np.outer((x[:,:16]@choi).ravel(),(x[:,:16]@choi).ravel().conj())for x in k)
    ideal=np.outer(want.ravel(),want.ravel().conj())
    err=float(np.max(np.abs(true-ideal)))
    bad=sum(np.outer((x[:,:16]@choi).ravel(),(x[:,:16]@choi).ravel().conj())for x in Pm)
    assert err<1e-14 and np.max(np.abs(bad-ideal))>1e-3
    # Dirty t=1 rejected as arbitrary full-state unitary: output logical map differs.
    dirty=k[0][:,16:]*np.sqrt(2)
    assert np.max(np.abs(dirty-u))>0.1
    out=dict(passed=True,actual_gate_matrix_size=32,clean_kraus_columns=32,choi_matrix_entries=65536,choi_max_error=err,omitted_payment_control_detected=True,dirty_ancilla_control_detected=True,scope='ideal local reset channel with t initially clean; no generic backend or circuit noise claim')
    (P/'hmr-independent.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=='__main__':run()

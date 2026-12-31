"""Kraus-level independent dense check for coherent HMR retirement.
No claim of physical noise; exactly M_x and known-clean t."""
import numpy as np,itertools,json,sys
def run():
    # Order a,b,c,y,t. 16-dimensional promised t=0 input.
    u=np.zeros((16,16),complex);k=[np.zeros((16,16),complex)for _ in range(2)];bad=[np.zeros((16,16),complex)for _ in range(2)]
    for j in range(16):
        a,b,c,y=[(j>>i)&1 for i in range(4)]
        t=a&b;v=j^((a&b&c)<<3);u[v,j]=1
        for m in range(2):
            # true H on temporary followed computational measurement
            bad[m][v,j]=((-1)**(m*t))/np.sqrt(2)
            k[m][v,j]=bad[m][v,j]*(-1)**(m*a*b)
    assert all(np.array_equal(kk*np.sqrt(2),u) for kk in k)
    assert np.max(np.abs(sum(kk.conj().T@kk for kk in k)-np.eye(16)))<1e-14
    rng=np.random.default_rng(20261231150138);err=0.;control=0
    for _ in range(128):
        v=rng.normal(size=16)+1j*rng.normal(size=16);v/=np.linalg.norm(v);target=u@v;rho=np.outer(target,target.conj())
        rho2=sum(np.outer(kk@v,(kk@v).conj())for kk in k)
        rho_bad=sum(np.outer(kk@v,(kk@v).conj())for kk in bad)
        err=max(err,float(np.max(np.abs(rho-rho2))));control+=bool(np.max(np.abs(rho-rho_bad))>1e-8)
    assert err<1e-14 and control==128
    return {'passed':True,'exact_basis_kraus_columns':32,'coherent_random_states':128,'omitted_payment_detected':control,'max_density_difference':err,'proof':'K_m=U/sqrt(2) for both m, so outcomes independent of logical state and channel exact; temporary AND initially clean. Uses two CCX, HMR and conditional CZ instead of three CCX.'}
if __name__=='__main__':print(json.dumps(run(),indent=2))

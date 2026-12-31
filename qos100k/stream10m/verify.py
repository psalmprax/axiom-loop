"""Independent dense oracle and exact analytic global observables for compact family."""
import numpy as np
from pathlib import Path
import subprocess,json,sys
def masks(n,k,j):
    if j==0:x={0};z=set()
    elif j==1:x={n-2};z=set()
    elif j==2:x=set(range(1,n,3));z=set()
    elif j==3:x=set(range(n));z=set()
    elif j==4:x=set();z=set(range(n))
    elif j==5:x={0,1};z={0,1}
    elif j==6:x={0};z={0}
    elif j==7:
        x=set(range(n));z={0,n-1}
        for a in range(0,3*k,3):z.symmetric_difference_update({a+2,a+3})
    elif j==8:x={n-2};z={n-3,n-1}
    else:raise ValueError('query')
    return x,z
def dense(n,k):
    assert n<=16
    ids=np.arange(1<<n,dtype=np.uint64);p=np.zeros(len(ids),np.uint8)
    for i in range(n-1):p^=((ids>>i)&(ids>>(i+1))&1).astype(np.uint8)
    for i in range(0,3*k,3):p^=(((ids>>i)&(ids>>(i+1))&((ids>>(i+2))^(ids>>(i+3))))&1).astype(np.uint8)
    amp=(1-2*p.astype(np.int16)).astype(np.int64)
    out=[]
    for j in range(9):
        x,z=masks(n,k,j);xx=sum(1<<i for i in x);zz=sum(1<<i for i in z)
        parity=np.array([(-1)**((int(i)&zz).bit_count()%2)for i in ids]);num=int(np.sum(amp*amp[ids^xx]*parity));yk=len(x&z)%4
        if yk%2:assert num==0
        elif yk==2:num=-num
        if num:
            a=abs(num);t=(a&-a).bit_length()-1;assert a==1<<t;out.append((1 if num>0 else -1,n-t))
        else:out.append((0,0))
    return out
def test(native):
    rows=[]
    for n in (4,7,10,13,16):
        for k in range(1,(n-1)//3+1):
            r=json.loads(subprocess.check_output([str(native),str(n),str(k)],text=True));a=dense(n,k)
            assert [(q['numerator'],q['denominator_exponent'])for q in r['observables']]==a
            rows.append({'width':n,'tiles':k,'all_9_observables_equal':True})
    r={'passed':True,'dense_cases':len(rows),'dense_exact_observables':9*len(rows),'rows':rows}
    return r
if __name__=='__main__':print(json.dumps(test(Path(sys.argv[1]).resolve()),indent=2))

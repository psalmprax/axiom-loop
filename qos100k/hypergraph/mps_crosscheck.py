"""Cross-backend independent exact MPS contraction of the 100k hypergraph circuit."""
from functools import lru_cache
import numpy as np,time,json,sys
from .benchmark import circuits,N,rss_kib
from .engine import compile_state,pauli_mean
from ..tensor.exact_mps import ExactMPS,ZERO,ONE,add,mul,conj,neg,norm_vec,scale
@lru_cache(maxsize=256)
def terms(key,xb,zb):
    dl,dr,raw=key;a=np.frombuffer(raw,dtype=np.int64).reshape(dl,2,dr,4);out=[]
    for s in (0,1):
        p=[(l,r,tuple(map(int,a[l,s,r])))for l in range(dl)for r in range(dr)if np.any(a[l,s,r])]
        b=[(l,r,tuple(map(int,a[l,s^xb,r])))for l in range(dl)for r in range(dr)if np.any(a[l,s^xb,r])]
        for l,r,x in p:
            for m,n,y in b:
                c=mul(x,conj(y))
                if zb and s:c=neg(c)
                if c!=ZERO:out.append((l*dl+m,r*dr+n,c))
    return tuple(out)
@lru_cache(maxsize=4096)
def step(key,L,xb,zb):
    dl,dr,_=key;out=[ZERO]*(dr*dr)
    for i,j,c in terms(key,xb,zb):
        if L[i]!=ZERO:out[j]=add(out[j],mul(L[i],c))
    return norm_vec(out)
def mean(s,x,z):
    x=set(x);z=set(z);L=(ONE,);den=0;twos=0;odd=1
    for i,t in enumerate(s.s):
        L,g=step(t.key,L,int(i in x),int(i in z));den+=2*t.e
        if not g:return 0,0
        k=(g&-g).bit_length()-1;twos+=k;odd*=g>>k
    v=scale(L[0],odd);k=len(x&z)%4
    for _ in range(k):v=(-v[2],-v[3],v[0],v[1])
    assert v[1:]==(0,0,0)
    if not v[0]:return 0,0
    a=abs(v[0]);p=(a&-a).bit_length()-1;assert a==1<<p
    return (1 if v[0]>0 else -1),den-twos-p
def run(path):
    base,opt=circuits(N);t=time.perf_counter();s=ExactMPS(N,max_bond=4)
    for g,*q in base:s.apply(g,*q)
    sec=time.perf_counter()-t;assert s.norm_is_one()
    h=compile_state(N,opt);rows=[]
    for name,x,z in [('local',[0],[]),('all_B',list(range(1,N,3)),[]),('global',list(range(N)),[]),('even_Y',[0,1],[0,1])]:
        t=time.perf_counter();m=mean(s,x,z);dt=time.perf_counter()-t;a=pauli_mean(h,x,z);assert m==(a['numerator'],a['denominator_exponent'])
        row={'name':name,'mps_exact':list(m),'hypergraph_exact':[a['numerator'],a['denominator_exponent']],'mps_contract_seconds':dt};rows.append(row);print(row,flush=True)
    r={'scope':'separate actual bounded-bond integer MPS baseline vs optimized hypergraph, same 100000-wire connected non-Clifford workload; exact ideal Pauli observables','passed':True,'width':N,'mps_bond':s.metrics()['max_bond'],'mps_baseline_CCZ':66666,'hypergraph_optimized_CCZ':33333,'mps_build_seconds':sec,'mps_metrics':s.metrics(),'peak_rss_kib':rss_kib(),'rows':rows}
    open(path,'w').write(json.dumps(r,indent=2));print(r,flush=True)
if __name__=='__main__':run(sys.argv[1])

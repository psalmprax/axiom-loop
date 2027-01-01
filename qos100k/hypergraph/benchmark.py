"""Full 100,000-wire connected non-Clifford workload, exact phase backend.
Independent integer transfer-matrix oracle for the specific chain.
"""
try:
    from .engine import *
except ImportError:
    from engine import *
import numpy as np,time,sys
try:
    import resource
except ImportError:
    resource=None
def rss_kib():return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource is not None else None
N=100000
def circuits(n=N):
    assert n>=4 and (n-1)%3==0
    base=[('H',i)for i in range(n)];opt=base[:]
    for a in range(0,n-1,3):
        b,c,d=a+1,a+2,a+3
        base += [('CCZ',a,b,c),('CCZ',a,b,d)]
        opt += [('CX',c,d),('CCZ',a,b,d),('CX',c,d)]
    return base,opt

def transfer(n,x,z):
    """Independent literal signs, no polynomial expansion or Gaussian elimination.
    Sum over each local triple plus next boundary a', using 2-entry exact transfer.
    """
    x=set(x);z=set(z);dp=[1,1]
    for a in range(0,n-1,3):
        b,c,d=a+1,a+2,a+3
        s=[int(i in x)for i in (a,b,c,d)]
        zz=[int(i in z)for i in (a,b,c)]
        K=[[0,0],[0,0]]
        for va,vb,vc,vd in product(range(2),repeat=4):
            w=(va&vb&(vc^vd))^((va^s[0])&(vb^s[1])&((vc^s[2])^(vd^s[3])))^(zz[0]&va)^(zz[1]&vb)^(zz[2]&vc)
            K[va][vd]+=1-2*w
        dp=[dp[0]*K[0][j]+dp[1]*K[1][j]for j in range(2)]
        if dp==[0,0]:break
    val=dp[0]+(-dp[1]if n-1 in z else dp[1]);k=len(x&z)%4
    if k%2:assert val==0
    elif k==2:val=-val
    if val==0:return 0,0
    ab=abs(val);twos=(ab&-ab).bit_length()-1;sgn=1 if val>0 else -1
    assert ab==1<<twos
    return sgn,n-twos

def run(out):
    n=N;base,opt=circuits(n);t=time.perf_counter();a=compile_state(n,base);t0=time.perf_counter()-t;t=time.perf_counter();b=compile_state(n,opt);t1=time.perf_counter()-t
    assert a.phase==b.phase and a.frame==b.frame and a.offset==b.offset
    assert all(v==frozenset((i,))for i,v in enumerate(b.frame))
    assert not any(b.offset)
    # Genuine connected hypergraph: union consecutive overlapping four-wire blocks.
    # A crossing cubic monomial exists for every nontrivial cut because
    # the interaction hypergraph is connected; real uniform phase cannot then factor.
    parent=list(range(n));sizes=[1]*n
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for term in b.phase:
        assert len(term)==3
        u,*vs=term
        for v in vs:
            aa,bb=find(u),find(v)
            if aa!=bb:
                if sizes[aa]<sizes[bb]:aa,bb=bb,aa
                parent[bb]=aa;sizes[aa]+=sizes[bb]
    assert len({find(i)for i in range(n)})==1
    queries=[('boundary_X',[0],[]),('middle_X',[50000],[]),('all_B_X',list(range(1,n,3)),[]),('all_C_X',list(range(2,n,3)),[]),('global_X',list(range(n)),[]),('global_Z',[],list(range(n))),('even_Y',[0,1],[0,1]),('odd_Y',[0],[0])]
    rows=[]
    for label,x,z in queries:
        t=time.perf_counter();r=pauli_mean(b,x,z);dt=time.perf_counter()-t;t=time.perf_counter();ref=transfer(n,x,z);dr=time.perf_counter()-t
        assert (r['numerator'],r['denominator_exponent'])==ref
        rows.append({'query':label,'x_support':len(x),'z_support':len(z),'exact':r,'independent_transfer':list(ref),'seconds':dt,'reference_seconds':dr}); print(rows[-1],flush=True)
    r={'passed':True,'scope':'exact connected uniformly prepared affine-cubic hypergraph state; not arbitrary 100k Clifford+T or physical QEC; exact ideal observables only','width':n,'touched_wires':n,'interaction_components':1,'nonzero_cubic_monomials':len(b.phase),'baseline_gates':typed_gate_counts(base),'optimized_gates':typed_gate_counts(opt),'baseline_total':len(base),'optimized_total':len(opt),'baseline_nonlinear':len(a.phase),'optimized_CCZ':sum(g[0]=='CCZ'for g in opt),'equivalent_exact_state_sha':a.sha(),'optimized_state_sha':b.sha(),'baseline_compile_seconds':t0,'optimized_compile_seconds':t1,'max_rss_kib':rss_kib(),'queries':rows}
    open(out,'w').write(json.dumps(r,indent=2));print({k:v for k,v in r.items()if k!='queries'},flush=True)
if __name__=='__main__':run(sys.argv[1])

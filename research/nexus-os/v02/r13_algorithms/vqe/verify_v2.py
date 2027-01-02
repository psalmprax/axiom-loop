"""Fresh independent explicit Pauli matrices, returned-state replay and matched-budgets."""
import ctypes as C, hashlib, json, pathlib,time, numpy as np
p=pathlib.Path(__file__).parent
lib=C.CDLL(str(p/'libvqe_compare.so'))
lib.vqe_host.argtypes=[C.c_uint32,C.POINTER(C.c_uint32),C.c_size_t,C.POINTER(C.c_int64)]
lib.vqe_host.restype=C.c_uint32
paulis=[np.eye(2),np.array([[0,1],[1,0]]),np.array([[0,-1j],[1j,0]]),np.diag([1,-1])]
def H(width,terms):
    h=np.zeros((1<<width,1<<width),complex)
    for code,coeff in terms:
        m=np.array([[1]])
        for i in reversed(range(width)): m=np.kron(m,paulis[(code>>(2*i))&3])
        h+=coeff/1000*m
    return h
def ry(theta):
    c=np.cos(theta/2);s=np.sin(theta/2)
    return np.array([[c,-s],[s,c]])
def replay(width,params):
    angles=np.array(params)*2*np.pi/256
    if width==1:return np.diag([1,np.exp(1j*angles[1])])@ry(angles[0])@np.array([1,0])
    q0=ry(angles[0])@np.array([1,0])
    q1_if0=ry(angles[1])@np.array([1,0]);q1_if1=ry(angles[2])@np.array([1,0])
    v=np.array([q0[0]*q1_if0[0],q0[1]*q1_if1[0],q0[0]*q1_if0[1],q0[1]*q1_if1[1]],complex)
    v[1:]*=np.exp(1j*angles[3:6]);return v
def args_for(width, terms, sweeps):
    a=[width,sweeps,len(terms)]
    for op,k in terms:a.extend([op,k&0xffffffff])
    return (C.c_uint32*len(a))(*a)
def call(which, src):
    out=(C.c_int64*16)()
    assert lib.vqe_host(which,src,len(src),out)==0
    return list(out)
rng=np.random.default_rng(20270114)
cases=[]
for name,terms in [('identity',[(0,10000)]),('single-Y-sign',[(2,-10000)]),('cancelled-offset',[(0,-9999),(3,10000)]),('nearly-degenerate',[(0,9999),(1,1),(3,-1)]),('off-axis',[(1,-3237),(2,1473),(3,7211)])]:cases.append((name,1,terms))
for j in range(32):
    codes=rng.choice(4,size=int(rng.integers(1,5)),replace=False)
    cases.append((f'fresh1-{j}',1,[(int(k),int(c) or 1) for k,c in zip(codes,rng.integers(-5000,5001,len(codes)))]))
for name,terms in [('bell-singlet',[(5,10000),(10,10000),(15,10000)]),('diagonal-edge',[(0,9999),(3,-9998),(12,9999),(15,-10000)]),('pure-YY',[(10,-1)]),('complex-coupled',[(6,8000),(9,-7500),(2,-500),(8,4400),(15,-17)]),('degenerate',[(15,-10000)]),('dense-cancel',[(k,(-1)**k*(9999-k)) for k in range(16)])]:cases.append((name,2,terms))
for j in range(48):
    codes=rng.choice(16,size=int(rng.integers(3,17)),replace=False)
    cases.append((f'fresh2-{j}',2,[(int(k),int(c) or 1) for k,c in zip(codes,rng.integers(-4000,4001,len(codes)))]))
rows=[];cold=[];warm=[]
for name,w,terms in cases:
    h=H(w,terms);eigen=float(np.linalg.eigvalsh(h)[0])
    for sweeps in range(1,17):
        src=args_for(w,terms,sweeps);out=[]
        for which in ((0,1) if sweeps%2 else (1,0)):
            t=time.perf_counter_ns();result=call(which,src);elapsed=time.perf_counter_ns()-t
            cold.append((which,w,sweeps,elapsed));out.append((which,result))
        result=dict(out)
        for which,r in result.items():
            v=replay(w,r[7:13]);estimate=r[0]/1e9;actual=float((v.conj()@h@v).real)
            assert abs(estimate-actual)<1e-8 and r[1]/1e9>=eigen-1e-11 and r[1]/1e9>=actual
            assert float(abs(np.vdot(v,v)-1))<1e-14 and r[0]<=r[2] and abs(r[2]/1e9-h[0,0].real)<=1e-9
            assert r[3]<=6+8*sweeps*(2 if w==1 else 6)
        b,c=result[0],result[1]
        rows.append(dict(name=name,width=w,terms=terms,sweeps=sweeps,eigen=eigen,baseline=b,challenger=c,energy_delta=(c[0]-b[0])/1e9,baseline_gap=b[0]/1e9-eigen,challenger_gap=c[0]/1e9-eigen))
        if sweeps in (1,4,8,16):
            # Alternating compiled-call timings, same input, complete actual execution;
            # excludes independent oracle and Python construction equally.
            for k in range(5):
                for which in ((0,1) if k%2 else (1,0)):
                    t=time.perf_counter_ns();r=call(which,src);warm.append((which,w,sweeps,time.perf_counter_ns()-t))
                    assert r==result[which]
summary={}
for w in (1,2):
    summary[str(w)]={}
    for sweeps in (1,2,4,8,16,None):
        group=[r for r in rows if r['width']==w and (sweeps is None or r['sweeps']==sweeps)]
        diff=np.array([r['energy_delta'] for r in group]);b=np.array([r['baseline_gap'] for r in group]);c=np.array([r['challenger_gap'] for r in group])
        obj={'cases':len(group),'wins':int(sum(diff<-1e-9)),'ties':int(sum(abs(diff)<=1e-9)),'losses':int(sum(diff>1e-9)),'median_baseline_gap':float(np.median(b)),'median_challenger_gap':float(np.median(c)),'max_baseline_gap':float(max(b)),'max_challenger_gap':float(max(c)),'worst_delta':float(max(diff)),'baseline_evals':sum(r['baseline'][3] for r in group),'challenger_evals':sum(r['challenger'][3] for r in group)}
        for label,ts in [('first',cold),('repeat',warm)]:
            times=[[v[3] for v in ts if v[0]==x and v[1]==w and (sweeps is None or v[2]==sweeps)] for x in (0,1)]
            if times[0]:obj[label+'_median_ns']=[float(np.median(t)) for t in times];obj[label+'_speedup']=obj[label+'_median_ns'][0]/obj[label+'_median_ns'][1]
        summary[str(w)][str(sweeps)]=obj
print(json.dumps(summary,indent=2))
def sha(f):return hashlib.sha256((p/f).read_bytes()).hexdigest()
report={'schema':'nexus.vqe.r13.validation.v1','seed':20270114,'scope':'host finite software comparison; no physical quantum advantage; independent eigvalsh only in oracle','cases':len(cases),'matched_arms':len(rows),'summary':summary,'timing_first_ns':cold,'timing_repeat_ns':warm,'rows':rows,'sources':{f:sha(f) for f in ('baseline.rs','algorithm.rs','verify.py','nostd.rs','host_ffi.rs','libvqe_opt.rlib','libvqe_compare.so')}}
(p/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')

"""Fresh independent NumPy Hermitian eigensolver/returned-circuit replay."""
import ctypes as C
import hashlib,json, pathlib, numpy as np
from itertools import product
p=pathlib.Path(__file__).parent
lib=C.CDLL(str(p/'libvqe.so'))
lib.vqe_host.argtypes=[C.POINTER(C.c_uint32),C.c_size_t,C.POINTER(C.c_int64)]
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
    q1_if0=ry(angles[1])@np.array([1,0])
    q1_if1=ry(angles[2])@np.array([1,0])
    # Bit order little-endian: q1 then q0. Independent closed-form tensor expansion.
    v=np.array([q0[0]*q1_if0[0],q0[1]*q1_if1[0],q0[0]*q1_if0[1],q0[1]*q1_if1[1]],complex)
    v[1:]*=np.exp(1j*angles[3:6])
    return v
def call(width, terms, sweeps=16):
    args=[width,sweeps,len(terms)]
    for op,k in terms:args.extend([op,k&0xffffffff])
    src=(C.c_uint32*len(args))(*args);out=(C.c_int64*16)()
    assert lib.vqe_host(src,len(args),out)==0
    return list(out)
rng=np.random.default_rng(20270112)
cases=[]
for name,terms in [('zero-energy-identity',[(0,1250)]),('single-Y',[(2,-1700)]),('non-axis',[(1,-2300),(2,1200),(3,-4300)]),('negative-offset',[(0,-1200),(1,1800),(3,2200)])]:
    cases.append((name,1,terms))
for j in range(24):
    cases.append((f'fresh1-{j}',1,[(k,int(c) or 1) for k,c in enumerate(rng.integers(-3000,3001,4))]))
for name,terms in [('bell-unique',[(5,-1000),(10,1000),(15,-1000)]),('ising',[(15,900),(3,-200),(12,300),(1,500),(4,-700)]),('Y-coupled',[(10,1700),(6,400),(9,-650),(2,230),(8,-220)]),('diagonal',[(0,200),(3,120),(12,-380),(15,490)])]:
    cases.append((name,2,terms))
for j in range(40):
    codes=rng.choice(16,size=int(rng.integers(3,17)),replace=False)
    cases.append((f'fresh2-{j}',2,[(int(k),int(c) or 1) for k,c in zip(codes,rng.integers(-2500,2501,len(codes)))]))
receipts=[]
for name,w,terms in cases:
    out=call(w,terms);h=H(w,terms);eigen=float(np.linalg.eigvalsh(h)[0]);v=replay(w,out[7:13]);replayed=float((v.conj()@h@v).real)
    norm=float(abs(np.vdot(v,v)-1));est=out[0]/1e9;upper=out[1]/1e9;initial=out[2]/1e9
    assert abs(est-replayed)<1e-8,(name,est,replayed)
    assert upper>=eigen-1e-11 and upper>=replayed,(name,upper,eigen)
    assert est<=initial+1e-9 and abs(initial-h[0,0].real)<=1e-9
    assert norm<1e-14 and out[3]==6+4*16*(2 if w==1 else 6)*2
    one=call(w,terms,1);assert one[3]<out[3] and out[0]<=one[0]+1
    receipts.append(dict(name=name,width=w,terms=terms,exact_eigen=eigen,energy=est,numerical_upper=upper,gap=est-eigen,replay_energy=replayed,norm_residual=norm,initial_energy=initial,one_sweep_energy=one[0]/1e9,evaluations=out[3],params=out[7:13]))
def sha(x):return hashlib.sha256((p/x).read_bytes()).hexdigest()
summary={}
for w in (1,2):
    group=[r for r in receipts if r['width']==w]
    gaps=np.array([r['gap'] for r in group])
    summary[str(w)]={'cases':len(group),'median_gap':float(np.median(gaps)),'max_gap':float(max(gaps)),'mean_gap':float(np.mean(gaps)),'under_0.01_energy':int(sum(gaps<.01)),'improved_from_initial':sum(r['energy']<r['initial_energy'] for r in group),'max_replay_error':max(abs(r['energy']-r['replay_energy']) for r in group)}
report={'schema':'nexus.vqe.validation.v1','scope':'bounded classical simulation, no physical advantage, exact eigen oracle used solely in independent test','seed':20270112,'optimizer_sweeps':16,'confirmed_variational_upper':len(receipts),'cases':receipts,'summary':summary,'sources':{x:sha(x) for x in ('algorithm.rs','verify.py','nostd.rs','host_ffi.rs','libvqe.rlib','libvqe.so')}}
(p/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(summary,indent=2))

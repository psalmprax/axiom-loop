"""Bounded proof-gated R13 algorithm challenger campaign.
Reuse AXIOM-LOOP's real portfolio dominance, locking and atomic checkpointing.
The native baseline remains unchanged. Scope: admitted simulator workloads.
"""
from __future__ import annotations
import argparse,ctypes as C,hashlib,itertools,math,random,statistics,time
from pathlib import Path
import numpy as np
from . import scientific_portfolio as portfolio
from . import scientific_dispatch as router

TRACKS=('qft','qpe','grover','shor','vqe','qaoa','hhl')
COUNTS=(8,9,16,16,16,12,16)
BASE='200e90e43196603f658963a3c506bfc2fd177baf'
SCHEMA='nexus.r13.algorithm-portfolio.v1'
S=10**9

class Result(C.Structure):
    _fields_=[('version',C.c_uint32),('kind',C.c_uint32),('count',C.c_uint32),('reserved',C.c_uint32),('values',C.c_int64*16)]
assert C.sizeof(Result)==144

def plan():
    """Fixed disjoint holdouts, no learned/tuned acceptance on the test score."""
    rng=random.Random(20270101337);rows={k:[] for k in TRACKS}
    for t in range(1,9):
        n=1<<t
        for _ in range(32):rows['qft'].append([t,rng.randrange(n),rng.randrange(2),rng.randrange(n)])
        for i in range(32):
            den=rng.randrange(1,65537);num=rng.randrange(den)
            if i%8==0:den=n;num=rng.randrange(n)
            elif i%8==1:den=2*n;num=2*rng.randrange(n)+1
            rows['qpe'].append([t,num,den])
    for _ in range(280):
        q=rng.randrange(1,7);n=1<<q;k=rng.randrange(1,n+1);rows['grover'].append([q,rng.randrange(11),k,*rng.sample(range(n),k)])
    rows['shor']=[[n,a,t] for n in (15,21) for a in range(2,n) if math.gcd(a,n)==1 for t in (4,5,6)]
    for w in (1,2):
        for _ in range(42):
            k=rng.randrange(1,(1<<(2*w))+1);ops=rng.sample(range(1<<(2*w)),k);cs=[rng.choice((-1,1))*rng.randrange(1,10001) for j in ops]
            for sweeps in (1,4,16):rows['vqe'].append([w,sweeps,k,*[x for pair in zip(ops,cs) for x in pair]])
    for n in range(2,7):
        m=n*(n-1)//2
        for mask in [1,(1<<m)-1]+[rng.randrange(1,1<<m) for _ in range(24)]:rows['qaoa'].append([n,mask])
    rows['hhl']=[list(x) for x in itertools.product(range(3),range(1,4),range(1,4),range(6))]
    return {k:[list(x) for x in dict.fromkeys(map(tuple,rows[k]))] for k in TRACKS}

def load_lib(path):
    p=Path(path).resolve();lib=C.CDLL(str(p));f=lib.nx_eval_algorithm
    f.argtypes=[C.c_char_p,C.c_size_t,C.POINTER(Result)];f.restype=C.c_uint32;return f

def payload(name,args,opt):return ('algorithm '+('opt-' if opt else '')+name+' '+' '.join(map(str,args))).encode()
def call(f,name,args,opt):
    data=payload(name,args,opt);out=Result();C.memset(C.byref(out),0xa5,C.sizeof(out));e=f(data,len(data),C.byref(out))
    if e:
        if bytes(out)!=b'\xa5'*144:raise ValueError('refusal mutated output')
        raise ValueError(f'algorithm refused {name} {e}')
    k=TRACKS.index(name);assert (out.version,out.kind,out.count,out.reserved)==(1,k+1+7*int(opt),COUNTS[k],0)
    assert all(v==0 for v in out.values[out.count:]);return list(out.values[:out.count])

def costs(name,args,old,new):
    if name=='qft':
        n=args[0];return ({'state_entries':1<<n,'statevector_gate_passes':n*(n+1)//2+n//2,'phase_roots':n*(n-1)//2},{'state_entries':1,'statevector_gate_passes':0,'phase_roots':1})
    if name=='qpe':
        t,num,den=args;N=1<<t;dyadic=(num*N)%den==0
        return ({'state_entries':2*N,'phase_complex_products':(t+t*(t-1)//2)*N//2},{'state_entries':1 if dyadic else N,'phase_complex_products':0 if dyadic else 2*N-2+N*t//2})
    if name=='grover':
        q,it,k,*_=args;N=1<<q;classes=1+int(k<N)
        return ({'state_amplitudes':N,'diffuser_amplitude_updates':N*it,'oracle_queries':it},{'state_amplitudes':classes,'diffuser_amplitude_updates':classes*it,'oracle_queries':it})
    if name=='shor':
        n,a,t=args;m=1<<t;groups={}
        for x in range(m):groups.setdefault(pow(a,x,n),[]).append(x)
        classes=set()
        for xs in groups.values():
            stride=xs[1]-xs[0] if len(xs)>1 else 0
            assert all(x==xs[0]+j*stride for j,x in enumerate(xs));classes.add((stride,len(xs)))
        return ({'fourier_phase_terms':m*m,'phase_rows':m},{'fourier_phase_terms':m*sum(k for _,k in classes),'phase_rows':m})
    if name=='vqe':
        # Same signed energy units and real objective evaluation count; do not rank unrelated metrics.
        return ({'energy_fixed':old[0],'objective_evaluations':old[3]},{'energy_fixed':new[0],'objective_evaluations':new[3]})
    if name=='qaoa':
        n,_=args;N=1<<n
        return ({'grid_distributions':129,'active_amplitudes':N,'mixer_pair_updates':129*n*N//2,'cost_phase_evaluations':129*N},{'grid_distributions':34,'active_amplitudes':N//2,'mixer_pair_updates':34*n*N//4,'cost_phase_evaluations':9*N//2})
    if name=='hhl':
        b,a,c,_=args;bh=0 if b==0 else 2;bp=2 if b==2 else 0;rot=len({a,c})
        # Explicit conservative common unit-weight primitive model, virtual swaps, not T count.
        baseline=8+bh+bp+2*sum(bool(a*j%4) for j in (1,2))+2+2*sum(bool((c-a)*j%4) for j in (1,2))+rot
        candidate=bh+bp+2*a.bit_count()+2*(a^c).bit_count()+rot
        return ({'abstract_primitives':baseline,'qubits':4,'reciprocal_controls':rot},{'abstract_primitives':candidate,'qubits':4,'reciprocal_controls':rot})
    raise ValueError(name)

P=[np.eye(2),np.array([[0,1],[1,0]]),np.array([[0,-1j],[1j,0]]),np.diag([1,-1])]
def fix(x):return math.floor(x*S+0.5) if x>=0 else math.ceil(x*S-0.5)
def check_vqe(args,v):
    w,s,k=args[:3];terms=list(zip(args[3::2],args[4::2]));assert len(terms)==k
    A=np.zeros((1<<w,1<<w),complex)
    for op,c in terms:A+=c/1000*(P[op&3] if w==1 else np.kron(P[(op>>2)&3],P[op&3]))
    assert all(0<=x<256 for x in v[7:13]);th=np.array(v[7:13])*2*np.pi/256;co=np.cos(th/2);si=np.sin(th/2)
    if w==1:z=np.array([co[0],si[0]*np.exp(1j*th[1])]);assert not any(v[9:13])
    else:z=np.array([co[0]*co[1],si[0]*co[2]*np.exp(1j*th[3]),co[0]*si[1]*np.exp(1j*th[4]),si[0]*si[2]*np.exp(1j*th[5])])
    E=float(np.vdot(z,A@z).real);eig=float(np.linalg.eigvalsh(A)[0]);maxeval=6+8*s*(2 if w==1 else 6)
    assert abs(np.vdot(z,z).real-1)<1e-12 and abs(v[0]/S-E)<0.5002e-9 and v[1]==v[0]+100 and v[1]/S>=eig-1e-12 and v[2]==fix(A[0,0].real) and v[0]<=v[2] and 1<=v[3]<=maxeval and 0<=v[4]<=v[3] and v[5]==0 and v[6]==w and v[13]==sum(abs(c) for _,c in terms)*10**6 and v[14:]==[1,256]
    return int(round(eig*S))

def source(lib):
    root=router.V02;paths=[root/'rust/algorithms.rs',*[p for d in ('r12_algorithms','r13_algorithms') for p in sorted((root/d).glob('*/algorithm.rs'))]]
    return {'benchmark_commit':BASE,'loop_portfolio':portfolio.source_identity(),'campaign_sha256':portfolio.sha(__file__),'native_library_sha256':portfolio.sha(lib),'algorithms':{str(p.relative_to(root)):portfolio.sha(p) for p in paths}}

def measured(f,name,rows):
    # Full API route, same cases and repeat count, alternating arm order. Timing is diagnostic only.
    old=[];new=[]
    for run in range(5):
        for opt in (False,True) if run%2==0 else (True,False):
            st=time.perf_counter_ns()
            for args in rows:call(f,name,args,opt)
            (new if opt else old).append(time.perf_counter_ns()-st)
    return {'incumbent_ns':old,'challenger_ns':new,'median_incumbent_ns':int(statistics.median(old)),'median_challenger_ns':int(statistics.median(new))}

def evaluate_track(f,k,rows):
    cases=[];admitted=[]
    for a in rows:
        old=call(f,k,a,False);ground=check_vqe(a,old) if k=='vqe' else None
        try:
            new=call(f,k,a,True)
            if k=='vqe':assert check_vqe(a,new)==ground;ok=True
            else:ok=old==new
            before,after=costs(k,a,old,new);win=ok and portfolio.dominates(after,before)
            decision='prefer_challenger' if win else 'retain_incumbent' if ok else 'reject_semantic_regression'
            reason=None if ok else 'complete receipt differs'
            if ok:admitted.append(a)
        except (ValueError,AssertionError,ArithmeticError) as exc:
            new=None;ok=False;before,after=costs(k,a,old,old)[0],None;decision='reject_refused_candidate';reason=type(exc).__name__
        cases.append({'args':a,'incumbent':old,'challenger':new,'ground_energy_fixed':ground,'semantic_verified':ok,'incumbent_cost':before,'challenger_cost':after,'decision':decision,'reason':reason})
    timing=measured(f,k,admitted) if admitted else None
    if timing is not None:timing['matched_cases']=len(admitted)
    return {'cases':cases,'timing':timing,'summary':{'cases':len(cases),'semantic_verified':sum(x['semantic_verified'] for x in cases),'preferred':sum(x['decision']=='prefer_challenger' for x in cases),'retained':sum(x['decision']=='retain_incumbent' for x in cases),'rejected':sum(x['decision'].startswith('reject_') for x in cases)}}

def verify_checkpoint(state,base,rows):
    if type(state) is not dict or set(state)!={*base,'tracks','seal'} or any(state[k]!=base[k] for k in base) or state['seal']!=router.digest({k:v for k,v in state.items() if k!='seal'}):raise ValueError('algorithm checkpoint stale or corrupt')
    if type(state['tracks']) is not dict or not state['tracks'].keys()<=rows.keys():raise ValueError('checkpoint tracks')
    for k,t in state['tracks'].items():
        if [x['args'] for x in t['cases']]!=rows[k]:raise ValueError('checkpoint plan mismatch')
        for x in t['cases']:
            a=x['args'];old=x['incumbent'];new=x['challenger']
            if new is None:
                if k=='vqe':assert check_vqe(a,old)==x['ground_energy_fixed']
                c0,c1=costs(k,a,old,old)[0],None;ok=False;expected='reject_refused_candidate'
                if type(x['reason']) is not str:raise ValueError('missing refusal reason')
            else:
                c0,c1=costs(k,a,old,new);ok=old==new if k!='vqe' else check_vqe(a,old)==check_vqe(a,new)==x['ground_energy_fixed'];expected='prefer_challenger' if ok and portfolio.dominates(c1,c0) else 'retain_incumbent' if ok else 'reject_semantic_regression'
                if x['reason']!=(None if ok else 'complete receipt differs'):raise ValueError('checkpoint refusal reason')
            if x['semantic_verified']!=ok or x['incumbent_cost']!=c0 or x['challenger_cost']!=c1 or x['decision']!=expected:raise ValueError('checkpoint decision changed')
        summary={'cases':len(t['cases']),'semantic_verified':sum(x['semantic_verified'] for x in t['cases']),'preferred':sum(x['decision']=='prefer_challenger' for x in t['cases']),'retained':sum(x['decision']=='retain_incumbent' for x in t['cases']),'rejected':sum(x['decision'].startswith('reject_') for x in t['cases'])}
        if t['summary']!=summary:raise ValueError('checkpoint summary changed')
    return {k:v for k,v in state.items() if k!='seal'}

def run(lib,workdir,max_tracks=7):
    if type(max_tracks) is not int or not 1<=max_tracks<=7:raise ValueError('bounded track budget')
    rows=plan();base={'schema':SCHEMA,'source':source(lib),'plan_sha256':router.digest(rows),'scope':'explicit R13 challengers alongside R12; finite deterministic input holdouts; no automatic source replacement or physical hardware claim'}
    root=Path(workdir);path=root/'algorithm-portfolio.json'
    with portfolio.lockdir(root):
        if path.is_symlink():raise ValueError('symlink checkpoint refused')
        state=verify_checkpoint(router.read_json(path),base,rows) if path.exists() else {**base,'tracks':{}}
        fresh=[k for k in TRACKS if k not in state['tracks']][:max_tracks];f=load_lib(lib) if fresh else None
        for k in fresh:
            state['tracks'][k]=evaluate_track(f,k,rows[k]);router.atomic_json(path,{**state,'seal':router.digest(state)})
        return {'schema':SCHEMA,'checkpoint_sha256':portfolio.sha(path),'completed_tracks':list(state['tracks']),'fresh_tracks':fresh,'fresh_algorithm_cases':sum(len(rows[k]) for k in fresh),'reused_tracks':len(state['tracks'])-len(fresh),'summaries':{k:t['summary'] for k,t in state['tracks'].items()},'timing':{k:t['timing'] for k,t in state['tracks'].items()},'complete':len(state['tracks'])==7}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--library',type=Path,required=True);p.add_argument('--workdir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--max-tracks',type=int,default=7);a=p.parse_args()
    if a.output.resolve().is_relative_to(a.workdir.resolve()) or a.output.resolve()==a.library.resolve():raise ValueError('protected output path')
    router.atomic_json(a.output,run(a.library,a.workdir,a.max_tracks));return 0
if __name__=='__main__':raise SystemExit(main())

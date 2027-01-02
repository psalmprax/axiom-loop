"""Exact native per-wire dependency-preserving idle scheduling at fixed makespan.
LP minimizes total calibrated first-order active idle exposure, using only
timing/calibration and no sampled failures.  Independent precedence verifier
and replay using original R9 noise/detector mapping with explicit start times.
"""
from pathlib import Path
import math,sys,io,lzma,json
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from scipy.stats import beta
from qiskit import qpy
import stim
import snapshot as snap
from hardware import decoder,thermal_pauli,require
from routed_stim import convert
out=Path(sys.argv[1]);prior=Path(sys.argv[2])
r13=snap.HERE.parent/'r13/binaries'
def info(qc):
    ans=[]
    for op in qc.data:
        name=op.operation.name
        ids=[qc.find_bit(q).index for q in op.qubits]
        if name=='barrier':duration=0.
        elif name=='measure':duration=snap.QUBITS[ids[0]]['readout_length']
        else:duration=snap.GATES[(name,tuple(ids))]['gate_length']
        ans.append((name,ids,duration))
    return ans
def schedule(qc,policy):
    ops=info(qc);n=len(ops);first={};last={};prev={};constraints=[]
    available=np.zeros(qc.num_qubits);start=np.zeros(n)
    for k,(name,ids,dur) in enumerate(ops):
        start[k]=max((available[i] for i in ids),default=0.)
        for i in ids:
            if i in prev:constraints.append((prev[i],k))
            prev[i]=k;available[i]=start[k]+dur
            if name!='barrier':
                first.setdefault(i,k);last[i]=k
    makespan=max(available)
    if policy=='asap':return start, makespan
    c=np.zeros(n)
    for i,k in first.items():
        weight=1.
        if policy=='calibrated':
            q=snap.QUBITS[i];weight=(1/(4*q['T1'])+1/(2*min(q['T2'],2*q['T1'])))*1e3
        c[k]-=weight;c[last[i]]+=weight
    a=[];b=[];v=[];rhs=[]
    for row,(i,j) in enumerate(constraints):
        a.extend([row,row]);b.extend([i,j]);v.extend([1.,-1.]);rhs.append(-ops[i][2])
    lp=linprog(c,A_ub=coo_matrix((v,(a,b)),shape=(len(rhs),n)).tocsr(),b_ub=np.asarray(rhs),bounds=[(0,max(0.,makespan-dur)) for _,_,dur in ops],method='highs')
    assert lp.success or lp.message
    require(lp.success,'schedule LP failed')
    # Explicit independent replay checks all wire dependencies, not solver status.
    return lp.x,makespan
def scheduled_convert(qc,src,starts,makespan):
    c=stim.Circuit();avail=np.zeros(qc.num_qubits);activated=set();record={};idle=0.;gaps=0;exposure=0.
    require(len(starts)==len(qc.data),'schedule cardinality')
    for k,(name,ids,duration) in enumerate(info(qc)):
        op=qc.data[k];start=float(starts[k]);require(math.isfinite(start) and start>=-1e-6 and start+duration<=makespan+1e-6,'time bound')
        require(all(start+1e-6>=avail[i] for i in ids),'dependency violation')
        for i in ids:
            gap=start-avail[i]
            if gap>1e-6 and i in activated:
                q=snap.QUBITS[i];t1=q['T1']*1000;t2=min(q['T2']*1000,2*t1)
                pauli=thermal_pauli(gap,t1,t2)
                c.append('PAULI_CHANNEL_1',[i],pauli)
                idle+=gap;gaps+=1;exposure+=sum(pauli)
        if name=='barrier':c.append('TICK')
        elif name=='measure':
            q=snap.QUBITS[ids[0]];p=(q['prob_meas1_prep0']+q['prob_meas0_prep1'])/2
            c.append('X_ERROR',ids,p);bit=qc.find_bit(op.clbits[0]).index
            require(bit not in record,'measurement reuse');record[bit]=c.num_measurements;c.append('M',ids)
        else:
            g=snap.GATES[(name,tuple(ids))]
            if name=='rz':
                angle=float(op.operation.params[0]);k0=round(angle/(math.pi/2));require(abs(angle-k0*math.pi/2)<1e-8,'non-Clifford')
                if k0%4:c.append({1:'S',2:'Z',3:'S_DAG'}[k0%4],ids)
            elif name=='ecr':
                a,b=ids;c.append('S',[a]);c.append('SQRT_X',[b]);c.append('CX',[a,b]);c.append('X',[a])
            elif name in {'id','sx','x','reset'}:c.append({'id':'I','sx':'SQRT_X','x':'X','reset':'R'}[name],ids)
            else:raise ValueError(name)
            r=g.get('gate_error',0.)
            if r:
                dimension=2**len(ids);p=r*(dimension+1)/dimension
                c.append('DEPOLARIZE1' if len(ids)==1 else 'DEPOLARIZE2',ids,p)
        for i in ids:avail[i]=start+duration
        if name!='barrier':activated.update(ids)
    require(set(record)==set(range(src.num_measurements)),'record census')
    n=0
    for op in src.without_noise().flattened():
        if op.name in {'M','MX','MR','MRX'}:n+=len(op.targets_copy())
        elif op.name in {'DETECTOR','OBSERVABLE_INCLUDE'}:
            ts=[stim.target_rec(record[n+t.value]-src.num_measurements) for t in op.targets_copy()]
            c.append(op.name,ts,op.gate_args_copy())
    require(n==src.num_measurements and c.num_measurements==src.num_measurements and c.num_detectors==src.num_detectors and c.num_observables==src.num_observables,'detector census')
    # All policies must be identical to original converted noiseless circuit.
    require(c.without_noise()==convert(qc,src).without_noise(),'ideal operation stream drift')
    c.without_noise().detector_error_model()
    det,obs=c.without_noise().compile_detector_sampler(seed=82197).sample(4096,separate_observables=True)
    require(not np.any(det) and not np.any(obs),'ideal check')
    return c,dict(idle_ns=idle,gaps=gaps,idle_exposure=exposure,makespan_ns=max(avail),used_qubits=len(activated))
def correlated(c):
    ans=stim.Circuit()
    for op in c.flattened():
        ans.append(op)
        if op.name=='CX':
            ts=op.targets_copy()
            for a,b in zip(ts[::2],ts[1::2]):
                ans.append('CORRELATED_ERROR',[stim.target_z(a.value),stim.target_z(b.value)],.0005)
    return ans
def eval(c,src,b):
    m=decoder(src);ans={}
    for k,case in [('nominal',c),('synthetic_zz',correlated(c))]:
        n=65536;f=0
        sampler=case.compile_detector_sampler(seed=9325917+100*int(b=='z')+int(k=='synthetic_zz'))
        for _ in range(16):
            de,ob=sampler.sample(4096,separate_observables=True)
            f+=int(np.count_nonzero(np.any(m.decode_batch(de)!=ob,axis=1)))
        alpha=.05/16
        ans[k]=dict(shots=n,failures=f,rate=f/n,lower=(float(beta.ppf(alpha,f,n-f+1)) if f else 0.),upper=(float(beta.ppf(1-alpha,f+1,n-f)) if f<n else 1.))
    return ans
res={}
for b in 'xz':
    qc0,=qpy.load(io.BytesIO(lzma.decompress((r13/f'rot-13-0-0-{b}.qpy.xz').read_bytes())))
    with (prior/f'rot-13-0-0-{b}-exact3.qpy').open('rb') as f:qc1,=qpy.load(f)
    src=stim.Circuit((r13/f'rot-13-0-0-{b}.stim').read_text())
    res[b]={};allc={}
    for label,qc in [('original',qc0),('candidate',qc1)]:
        rr={};rp={}
        for policy in ('asap','unweighted','calibrated'):
            st,span=schedule(qc,policy)
            c,r=scheduled_convert(qc,src,st,span)
            rr[policy]=dict(resources=r,starts_ns=st.tolist())
            rp[policy]=c
        # Freeze best exact weighted idle exposure at fixed base ASAP makespan;
        # use only physical proxy, no noise outcomes.
        selected=min(rr,key=lambda p:(rr[p]['resources']['idle_exposure'],rr[p]['resources']['idle_ns'],p))
        res[b][label]=dict(policies=rr,selected=selected,asap_noise=eval(rp['asap'],src,b),selected_noise=eval(rp[selected],src,b))
        print(b,label,selected,{p:r['resources'] for p,r in rr.items()},res[b][label]['asap_noise'],res[b][label]['selected_noise'],flush=True)
(out/'idle-results.json').write_text(json.dumps(res,indent=2)+'\n')

"""Counterfactual exchange-native co-design, distinct from measured ECR model.

Two exchange pulses implement each physical CX. The computed projected channel
is Pauli-twirled; leakage is treated as an absorbing failure at each CNOT
boundary. This is a declared model, not a physical leakage detector.
"""
from calibration import device,load_profile
from joint_search import *
from nexus_hardware_r13_control import Wave,from_r12,coherent,cnot_channel
from hardware import thermal_pauli

def scenario(a,b):
    qs=[QUBITS[a],QUBITS[b]]
    t1=np.array([[q["T1"]*1000 for q in qs]])
    t2=np.array([[q["T2"]*1000 for q in qs]])
    tphi=1/np.maximum(1/np.minimum(t2,2*t1)-.5/t1,1e-12)
    return dict(alpha=2*np.pi*np.array([[q["anharmonicity"] for q in qs]]),freq=np.array([[q["frequency"] for q in qs]]),
                t1=t1,tphi=tphi,drive=np.array([1.]),offset=np.array([0.]),tau=np.array([.285]),temperature=np.array([.021]))

def objective_net(p,net):
    ids,pairs,paths,count,quality=net;weights={}
    for e in pairs:
        s=scenario(*e);m,_=coherent(p,s,96)
        # Proxy cost per exchange-native CNOT: coherent error, leakage, time
        # and decoherence cost. Hard exact parity constraint handled in lowering.
        cost=.001+2*m["mean_infidelity"]+6*m["mean_leakage"]+p.ns*float(np.sum(1/s["t1"]+1/s["tphi"]))
        weights[e]=max(1,round(cost*1e8))
    q=np.zeros_like(quality)
    for (a,b),path in paths.items():q[a,b]=sum(weights[tuple(sorted(e))] for e in bridge(path))
    return (ids,pairs,paths,count,q),weights

def convert_exchange(qc,src,p,channels):
    c=stim.Circuit();avail=[0.]*qc.num_qubits;activated=set();record={};loss=0.;logsurv=0.;count=0
    for op in qc.data:
        name=op.operation.name;ids=tuple(qc.find_bit(q).index for q in op.qubits)
        start=max(avail[i] for i in ids)
        for i in ids:
            gap=start-avail[i]
            if gap>1e-8 and i in activated:
                q=QUBITS[i];t1=q["T1"]*1000;t2=min(q["T2"]*1000,2*t1)
                c.append("PAULI_CHANNEL_1",[i],thermal_pauli(gap,t1,t2))
        if name=="cx":
            a,b=ids
            if ids not in channels:channels[ids]=cnot_channel(p,scenario(a,b),192)
            ch=channels[ids];q=ch["probabilities"];s=ch["survival"]
            loss+=ch["leakage"];logsurv+=math.log(s);count+=1
            c.append("CX",ids)
            c.append("PAULI_CHANNEL_2",ids,[q[x+y]/s for x in "IXYZ" for y in "IXYZ" if x+y!="II"])
            # Conservative explicit local-pulse count in decomposition; ideal
            # local gates in channel calculation, here independent calibrated
            # pulse error approximations. No claim ECR active error is used.
            for i,typ,k in ((a,"sx",2),(a,"x",2),(b,"sx",4)):
                e=1.5*GATES[typ,(i,)]["gate_error"]
                if not 0<=e<.75:raise ValueError("local pulse")
                for _ in range(k):
                    if e:c.append("DEPOLARIZE1",[i],e)
            dur=2*p.ns+max(2*GATES["sx",(a,)]["gate_length"]+2*GATES["x",(a,)]["gate_length"],4*GATES["sx",(b,)]["gate_length"])
        elif name=="h":
            c.append("H",ids);g=GATES["sx",ids];dur=g["gate_length"]
            if g["gate_error"]:c.append("DEPOLARIZE1",ids,1.5*g["gate_error"])
        elif name=="reset":c.append("R",ids);dur=GATES["reset",ids]["gate_length"]
        elif name=="measure":
            q=QUBITS[ids[0]];dur=q["readout_length"]
            c.append("X_ERROR",ids,(q["prob_meas0_prep1"]+q["prob_meas1_prep0"])/2)
            bit=qc.find_bit(op.clbits[0]).index
            require(bit not in record,"classical reused");record[bit]=c.num_measurements;c.append("M",ids)
        else:raise ValueError(name)
        for i in ids:avail[i]=start+dur
        activated.update(ids)
    n=0
    for op in src.without_noise().flattened():
        if op.name in {"M","MX","MR","MRX"}:n+=len(op.targets_copy())
        elif op.name in {"DETECTOR","OBSERVABLE_INCLUDE"}:
            c.append(op.name,[stim.target_rec(record[n+t.value]-src.num_measurements) for t in op.targets_copy()],op.gate_args_copy())
    require(n==src.num_measurements and c.num_detectors==src.num_detectors and c.num_observables==1,"detector mapping")
    c.without_noise().detector_error_model()
    return c,dict(cx=count,exchange_pulses=2*count,qubits=len(activated),duration_ns=max(avail),leakage_union_upper=min(1.,loss),no_leak_probability=math.exp(logsurv))

def run(lib,control,out):
    fn=load_annealer(lib);d=load_profile(HERE/"profiles/brisbane.json.xz")
    base=Wave(**control["baseline"]);cand=Wave(**control["selected"])
    rows=[]
    with device(d):
        net=route_network(1,0,50000)
        # Freeze same topology layouts on pulse-conditioned cost surrogate,
        # not Monte Carlo holdout. Compare two pulse designs on both layouts.
        layouts=[]
        for name,p in (("r12",base),("r13",cand)):
            pn,w=objective_net(p,net)
            ps=[placement(fn,native("x",3),pn,100000,151230+i,"joint") for i in range(6)]
            pm=min(ps,key=lambda v:v[1])[0]
            layouts.append((name,pm,pn,w))
        channels={"r12":{},"r13":{}}
        for layout,pmap,pn,w in layouts:
            for pname,p in (("r12",base),("r13",cand)):
                for b in "xz":
                    src=native(b,3);qc=lower(src,pmap,pn,linear_output=True,edge_weights=w)
                    val=audit_counts(src,AerSimulator(method="stabilizer",max_parallel_threads=1).run(qc,shots=128,seed_simulator=151299).result().get_counts());require(val["raw_syndrome_shots"]==val["raw_observable_flips"]==0,"ideal replay")
                    c,res=convert_exchange(qc,src,p,channels[pname]);locs,_,n,o=signatures(c)
                    mat,dec,dist=posterior(locs,n,o);del mat
                    r=[]
                    for j,label in enumerate(("nominal","drift")):
                        from async_trial import profile
                        cc=profile(c,label);shots=65536
                        ds,y=cc.compile_detector_sampler(seed=151300+j*173+(b=="z")*101).sample(shots,separate_observables=True)
                        f=int(np.count_nonzero(dec[np.asarray(masks(ds),dtype=np.int64)]!=y[:,0]))
                        # Drift applies to conditional Pauli noise only; leakage
                        # remains nominal in that declared stress scenario.
                        upper=1-res["no_leak_probability"]*(1-f/shots)
                        r.append(dict(profile=label,shots=shots,conditional_failures=f,modeled_failure_with_leakage=upper))
                    files=save("exchange-"+layout+"-"+pname+"-"+b,src,qc)
                    row=dict(layout=layout,pulse=pname,basis=b,mapping=pmap,resources=res,ideal=val,rows=r,**files)
                    rows.append(row);out.write_text(json.dumps(dict(scope="counterfactual exchange-native Brisbane calibration replay; no actual exchange calibration; ideal local control plus measured pulse error proxy; projected Pauli twirl and absorbing boundary leakage",source=d["source"],source_blob=d["blob_sha"],rows=rows),indent=2));print(layout,pname,b,res,r,flush=True)
    return rows
if __name__=="__main__":run(sys.argv[1],json.loads(Path(sys.argv[2]).read_text()),Path(sys.argv[3]))

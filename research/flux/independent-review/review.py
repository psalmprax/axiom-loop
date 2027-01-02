"""Independent, deterministic adversarial checks; do not treat as proof of all models."""
import pathlib,sys,random,itertools,json,math,hashlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import metagenesis as m
rng=random.Random(921781)
report={"source_sha256":hashlib.sha256((ROOT/"metagenesis.py").read_bytes()).hexdigest()}
count=0; statuses={}; failures=[]; counters=0
for i in range(120):
    a=tuple(range(1+i%3)); n=1+i%8
    outs=tuple(rng.randrange(3) for _ in range(n)); edges=tuple(tuple(rng.randrange(n) for _ in a) for _ in range(n))
    def truth(w):
        st=0
        for x in w: st=edges[st][x]
        return outs[st]
    for cap in (1,4,12):
        for lim in (1,4,17,60,200):
            h=i%5; log=[]
            def oracle(w):log.append(w);return truth(w)
            access=m.ExactAccess(oracle,lim)
            r=m.infer_context(access,a,h,cap)
            count+=1; statuses[r.status]=statuses.get(r.status,0)+1
            if len(log)>lim or len(set(log))!=len(log) or r.reads!=len(log) or r.preparations!=len(log) or r.symbol_steps!=sum(map(len,log)):
                failures.append(["budget",i,cap,lim])
            if r.horizon>=0:
                if r.model is None or any(r.model.predict(w)!=truth(w) for k in range(r.horizon+1) for w in itertools.product(a,repeat=k)):
                    failures.append(["claimed_horizon",i,cap,lim])
                counters+=1
            if r.status=="EXACT_HORIZON" and r.horizon!=h:failures.append(["full_horizon",i,cap,lim])
            if r.model and len(r.model.outputs)>cap:failures.append(["state_cap",i,cap,lim])
report["exact_cases"]=count;report["status_counts"]=statuses;report["nonempty_certificates"]=counters;report["failures"]=failures
# Indistinguishability beyond tested horizon
seen=[]
def delayed(w):seen.append(w);return int(len(w)>=5)
r=m.infer_context(m.ExactAccess(delayed,32),(0,),4)
report["delayed_alternative"]={"status":r.status,"horizon":r.horizon,"prediction_len5":r.model.predict((0,)*5),"truth_len5":1,"longest_observation":max(map(len,seen))}
# Deterministic correlated observations are outside the statistical model.
r=m.infer_context(m.ShotAccess(lambda w:1,16),(0,),3)
report["correlated_readout_countermodel"]={"latent_bit":0,"observed_bit":1,"status":r.status,"predicted_empty":r.model.predict(()),"preparations":r.preparations,"note":"Deliberate bias/assumption violation, not a bug or genuine guarantee."}
# Worst-case Bernoulli(p=0.5) calculations independently bound chance of any signed certificate.
for L in (1,16,128):
    probs=[]
    for n in (16,32,64,128):
        r=math.sqrt(math.log(2*L*4/.05)/(2*n))
        p=sum(math.comb(n,k) for k in range(n+1) if abs(k/n-.5)>r)/2**n
        probs.append(p)
    report.setdefault("shot_union_upper",{})[str(L)]={"checkpoints":probs,"all_words_upper":L*sum(probs),"target_alpha":.05}
# Actual generated noisy runs under valid independent Bernoulli assumptions.
stats={};shot_errors=0
for i in range(200):
    p=(.05,.25,.49)[i%3]
    log=[]; h=i%3
    def noisy(w):
        log.append(w)
        return int(rng.random()<(p if len(w)%2==0 else 1-p))
    acc=m.ShotAccess(noisy,16)
    r=m.infer_context(acc,(0,),h)
    stats[r.status]=stats.get(r.status,0)+1
    if r.preparations!=len(log) or len(log)>16*128 or r.symbol_steps!=sum(map(len,log)):
        failures.append(["shots_budget",i])
    if r.horizon>=0 and any(r.model.predict((0,)*k)!=k%2 for k in range(r.horizon+1)):
        shot_errors+=1
report["shot_cases"]=200;report["shot_status_counts"]=stats;report["shot_wrong_horizons"]=shot_errors
# Random tables and known mutation adversary, independent associativity oracle.
op_status={}; op_cases=0
tables=[tuple((a^b) for a,b in itertools.product(range(4),repeat=2))]
for k in range(16):
    t=list(tables[0]); t[k]=(t[k]+1)%4;tables.append(tuple(t))
tables += [tuple(rng.randrange(4) for _ in range(16)) for i in range(100)]
for t in tables:
    truth=all(t[4*t[4*a+b]+c]==t[4*a+t[4*b+c]] for a,b,c in itertools.product(range(4),repeat=3))
    for lim in (1,8,12,16):
        log=[]
        def oracle(a,b):log.append((a,b));return t[4*a+b]
        r=m.audit_operation(oracle,lim)
        op_cases+=1; op_status[r["status"]]=op_status.get(r["status"],0)+1
        if len(log)>lim or len(log)!=r["reads"] or len(log)!=len(set(log)):failures.append(["op_budget",lim])
        if r["status"]=="EXACT_TABLE" and (lim!=16 or r["table"]!=t or r["associative"]!=truth):failures.append(["op_claim",lim])
        if lim==16 and r["status"]!="EXACT_TABLE":failures.append(["op_complete",lim])
report["operation_cases"]=op_cases;report["operation_status_counts"]=op_status
# Type confusion controls.
for v in (1.0,True,7,-1):
    try:r=m.audit_operation(lambda a,b:v); ans={"status":r["status"],"reads":r["reads"]}
    except Exception as e:ans={"exception":type(e).__name__,"detail":str(e)}
    report.setdefault("malformed_operations",{})[repr(v)]=ans
print(json.dumps(report,indent=2))

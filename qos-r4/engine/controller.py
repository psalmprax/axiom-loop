"""AXIOM-QOS R4 durable, proof-gated continuation of an R3 incumbent.

Only locally trusted pass functions may be registered. A warm checkpoint
anchor is a SHA-256 digest retained by the caller outside the checkpoint
directory. Without that trust we replay the exact source-to-best proof.
"""
from pathlib import Path
import contextlib,fcntl,gzip,hashlib,json,os,sqlite3,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[2]
for p in (ROOT/"qos-r3/optimizer",ROOT/"qos-r4/proof",ROOT/"qos-r4/selection",ROOT/"qos-r4/parallel"):
    sys.path.insert(0,str(p))
import checkpoint_optimizer as r3
from semantic_proof import validate,metric,strict_pareto,verify,canonical,digest,ProofRefusal
VERSION="qos.r4.continuation.v1"
class Refusal(ValueError):pass

def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def file_sha(path):
    if path.is_symlink() or not path.is_file():raise Refusal("invalid artifact path")
    h=hashlib.sha256()
    with path.open("rb")as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def valid_sha(h):return type(h)is str and len(h)==64 and all(c in "0123456789abcdef" for c in h)
def verify_file(directory,h,pin):
    if not valid_sha(h) or not valid_sha(pin):raise Refusal("invalid artifact SHA")
    if file_sha(directory/(h+".json.gz"))!=pin:raise Refusal("sealed artifact byte hash mismatch")
def fsync_dir(p):
    fd=os.open(p,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".r4-")
    try:
        with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path);fsync_dir(path.parent)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def read_json(path):
    raw=Path(path).read_bytes();x=json.loads(raw)
    if canonical(x)!=raw:raise Refusal("noncanonical checkpoint")
    return x
def put_circuit(directory,c):
    validate(c);raw=canonical(c);h=sha_bytes(raw);p=directory/(h+".json.gz")
    if p.exists():
        if get_circuit(directory,h)!=c:raise Refusal("immutable circuit artifact mismatch")
    else:atomic(p,gzip.compress(raw,compresslevel=5,mtime=0))
    return h
def get_circuit(directory,h):
    if not valid_sha(h):raise Refusal("invalid artifact hash")
    p=directory/(h+".json.gz")
    if p.is_symlink():raise Refusal("artifact symlink")
    with gzip.open(p,"rb") as f:raw=f.read(512*1024*1024+1)
    if len(raw)>512*1024*1024 or sha_bytes(raw)!=h:raise Refusal("artifact hash or size mismatch")
    c=json.loads(raw);validate(c)
    if canonical(c)!=raw:raise Refusal("noncanonical circuit artifact")
    return c
def put_cert(directory,cert):
    raw=canonical(cert);h=sha_bytes(raw);p=directory/"proofs"/(h+".json.gz")
    if p.exists():
        if get_cert(directory,h)!=cert:raise Refusal("immutable certificate mismatch")
    else:atomic(p,gzip.compress(raw,compresslevel=5,mtime=0))
    return h,file_sha(p)
def get_cert(directory,h):
    if not valid_sha(h):raise Refusal("invalid certificate SHA")
    p=directory/"proofs"/(h+".json.gz")
    if p.is_symlink():raise Refusal("certificate symlink")
    with gzip.open(p,"rb")as f:raw=f.read(256*1024*1024+1)
    if len(raw)>256*1024*1024 or sha_bytes(raw)!=h:raise Refusal("certificate hash or size mismatch")
    cert=json.loads(raw)
    if canonical(cert)!=raw:raise Refusal("noncanonical certificate")
    return cert
def verify_cert_file(directory,h,pin):
    if not valid_sha(h) or not valid_sha(pin) or file_sha(directory/"proofs"/(h+".json.gz"))!=pin:raise Refusal("sealed certificate byte hash mismatch")
@contextlib.contextmanager
def locked(directory):
    directory.mkdir(parents=True,exist_ok=True);p=directory/"checkpoint.lock"
    if p.is_symlink():raise Refusal("checkpoint lock symlink")
    with p.open("a+b") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        try:yield
        finally:fcntl.flock(f,fcntl.LOCK_UN)
def state_hash(s):return digest(s)
def save(directory,s):
    raw=canonical(s);h=state_hash(s);snap=directory/"states"/(h+".json")
    if snap.exists():
        if snap.read_bytes()!=raw:raise Refusal("immutable state snapshot mismatch")
    else:atomic(snap,raw)
    atomic(directory/"state.json",raw);return h
def recover_anchor(directory,trusted_anchor):
    """Explicit restore of the last externally anchored snapshot after a crash."""
    directory=Path(directory)
    if type(trusted_anchor)is not str or len(trusted_anchor)!=64 or any(c not in "0123456789abcdef" for c in trusted_anchor):raise Refusal("invalid anchor")
    with locked(directory):
        s=read_json(directory/"states"/(trusted_anchor+".json"))
        if state_hash(s)!=trusted_anchor:raise Refusal("snapshot hash mismatch")
        _validate_state(s)
        get_circuit(directory,s["source_sha256"]);get_circuit(directory,s["best_sha256"]);verify_cert_file(directory,s["certificate_sha256"],s["certificate_file_sha256"])
        return {"anchor":save(directory,s),"recovered":True,"note":"unanchored tail deliberately not adopted"}

def r3_sources(db_path,receipt):
    p=Path(db_path).resolve()
    with contextlib.closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)) as db:
        return r3._load(db,receipt["source_sha256"]),r3._load(db,receipt["best_sha256"])
def adopt_r3(directory,db_path,receipt,*,prior_registry=None,prior_anchor=None,trusted_prior_anchor_sha256=None,prior_certificate=None):
    """Cold migration: verifies actual original→best and full R3 journal once."""
    directory=Path(directory)
    with locked(directory):
        if (directory/"state.json").exists():raise Refusal("R4 checkpoint already exists; resume it")
        from incremental_proof import certify,identity
        source,best=r3_sources(db_path,receipt)
        if trusted_prior_anchor_sha256 is not None:
            from checkpoint_reopen import reopen
            if prior_registry is not None:raise Refusal("R3 warm anchor supports default registry only")
            checked=reopen(source,best,receipt,db_path,anchor=prior_anchor,trusted_anchor_sha256=trusted_prior_anchor_sha256)
            if checked.get("passed")is not True or prior_certificate is None or digest(prior_certificate)!=checked["incremental_certificate_sha256"]:raise Refusal("R3 anchor/certificate mismatch")
            cert=prior_certificate
        else:
            if not r3.verify_selection(source,best,receipt,db_path=db_path,registry=prior_registry):raise Refusal("R3 original/selection proof refused")
            cert=certify(source,best)
        sh=put_circuit(directory,source);bh=put_circuit(directory,best)
        if cert.get("passed")is not True or cert["source_sha256"]!=sh or cert["candidate_sha256"]!=bh:raise Refusal("initial incremental certificate refused")
        cert_sha,cert_file_sha=put_cert(directory,cert)
        s={"version":VERSION,"proof_identity":identity(),"parent_certificate_sha256":cert_sha,"parent_certificate_file_sha256":cert_file_sha,"source_sha256":sh,"source_file_sha256":file_sha(directory/(sh+".json.gz")),"parent_best_sha256":bh,"parent_best_file_sha256":file_sha(directory/(bh+".json.gz")),"parent_receipt":receipt,"parent_receipt_sha256":digest(receipt),"base_metric":metric(best),"best_sha256":bh,"best_file_sha256":file_sha(directory/(bh+".json.gz")),"best_metric":metric(best),"certificate_sha256":cert_sha,"certificate_file_sha256":cert_file_sha,"events":[]}
        return {"anchor":save(directory,s),"state":s}
def _validate_state(s):
    keys={"version","proof_identity","parent_certificate_sha256","parent_certificate_file_sha256","source_sha256","source_file_sha256","parent_best_sha256","parent_best_file_sha256","parent_receipt","parent_receipt_sha256","base_metric","best_sha256","best_file_sha256","best_metric","certificate_sha256","certificate_file_sha256","events"}
    if type(s)is not dict or set(s)!=keys or s["version"]!=VERSION:raise Refusal("invalid R4 state")
    p=s["parent_receipt"]
    if not all(valid_sha(s[k]) for k in ("source_sha256","source_file_sha256","parent_best_sha256","parent_best_file_sha256","best_sha256","best_file_sha256","parent_receipt_sha256","parent_certificate_sha256","parent_certificate_file_sha256","certificate_sha256","certificate_file_sha256")):raise Refusal("invalid state hashes")
    if digest(p)!=s["parent_receipt_sha256"] or p["source_sha256"]!=s["source_sha256"] or p["best_sha256"]!=s["parent_best_sha256"] or p["best_metric"]!=s["base_metric"]:raise Refusal("R3 parent binding mismatch")
    prev=s["parent_receipt_sha256"];best=s["parent_best_sha256"];fp=s["parent_best_file_sha256"];m=s["base_metric"];seen=set()
    for i,e in enumerate(s["events"],1):
        if e["seq"]!=i or e["prev"]!=prev or e["input"]!=best or e["input_metric"]!=m or e["hash"]!=digest({k:v for k,v in e.items()if k!="hash"}):raise Refusal("broken R4 event chain")
        key=(best,e["fingerprint"])
        if key in seen:raise Refusal("duplicate R4 attempt")
        seen.add(key)
        if e["decision"]=="accepted":
            if not strict_pareto(m,e["output_metric"]):raise Refusal("non-Pareto accepted event")
            best=e["output"];m=e["output_metric"];fp=e["output_file_sha256"]
            if not e["certificate_sha256"]:raise Refusal("accepted event has no certificate")
        elif e["decision"]=="rejected":
            if e["output"]!=best or e["output_metric"]!=m or e["output_file_sha256"]!=fp or e["certificate_sha256"] is not None:raise Refusal("rejected event changed incumbent")
        else:raise Refusal("invalid disposition")
        prev=e["hash"]
    if best!=s["best_sha256"] or m!=s["best_metric"] or fp!=s["best_file_sha256"]:raise Refusal("incumbent mismatch")
    accepted=[e for e in s["events"] if e["decision"]=="accepted"]
    expected=accepted[-1]["certificate_sha256"] if accepted else s["parent_certificate_sha256"]
    expected_file=accepted[-1]["certificate_file_sha256"] if accepted else s["parent_certificate_file_sha256"]
    if s["certificate_sha256"]!=expected or s["certificate_file_sha256"]!=expected_file:raise Refusal("certificate binding mismatch")
    return seen,prev

def _registry_manifest(registry):
    if not registry or len(registry)>128 or len({p.name for p in registry})!=len(registry):raise Refusal("invalid pass registry")
    return [(p,p.manifest()) for p in registry]
def run(directory,registry,*,selector=None,max_passes=64,trusted_anchor=None,proof_limits=None):
    """Resume R4 from exact R3 parent. Selector may reorder but never drop passes."""
    from incremental_proof import certify,identity
    if proof_limits is not None:raise Refusal("R4 controller uses fixed default proof limits")
    directory=Path(directory);manifest=_registry_manifest(registry)
    if type(max_passes)is not int or not 0<=max_passes<=1024:raise Refusal("invalid pass budget")
    with locked(directory):
        s=read_json(directory/"state.json")
        seen,prev=_validate_state(s)
        if s["proof_identity"]!=identity():raise Refusal("proof implementation identity changed; independently recertify migration")
        external=trusted_anchor is not None
        if external and state_hash(s)!=trusted_anchor:raise Refusal("external checkpoint anchor mismatch")
        if not external and max_passes>0:raise Refusal("resume requires the caller-held state anchor; use read-only audit without an anchor")
        start=time.perf_counter_ns()
        verify_file(directory,s["source_sha256"],s["source_file_sha256"]);verify_file(directory,s["best_sha256"],s["best_file_sha256"]);verify_cert_file(directory,s["certificate_sha256"],s["certificate_file_sha256"])
        historical={(r["input_sha256"],r["pass"]["fingerprint"]) for r in s["parent_receipt"]["records"] if r["reason"] in ("strict_pareto_exact","no_strict_pareto")}
        pending_now=any((s["best_sha256"],pm["fingerprint"])not in seen and (s["best_sha256"],pm["fingerprint"])not in historical for p,pm in manifest)
        need_parse=not external or (max_passes>0 and pending_now)
        source=get_circuit(directory,s["source_sha256"]) if need_parse else None
        best=get_circuit(directory,s["best_sha256"]) if need_parse else None
        if need_parse and metric(best)!=s["best_metric"]:raise Refusal("artifact cost mismatch")
        # Trust only the caller-pinned exact prior state or live proof.
        if not external:verify(source,best,limits=proof_limits)
        validation_ns=time.perf_counter_ns()-start
        prior=get_cert(directory,s["certificate_sha256"]) if external and need_parse else None
        prior_sha=s["certificate_sha256"] if prior is not None else None
        made=0;accepted=0;results=[]
        while made<max_passes:
            bh=s["best_sha256"]
            # R3 exact completed fingerprints on the same incumbent remain valid
            # scheduling evidence; R4 proof cache is stronger but never reruns
            # unchanged compatible R3 methods merely because the controller changed.
            historical={(r["input_sha256"],r["pass"]["fingerprint"]) for r in s["parent_receipt"]["records"] if r["reason"] in ("strict_pareto_exact","no_strict_pareto")}
            eligible=[(p,pm)for p,pm in manifest if (bh,pm["fingerprint"])not in seen and (bh,pm["fingerprint"])not in historical]
            if not eligible:break
            if selector is not None:
                history=[{"pass":{"name":e["pass"],"fingerprint":e["fingerprint"]},"decision":e["decision"],"input_metric":e["input_metric"],"output_metric":e["output_metric"],"output_sha256":e["output"]}for e in s["events"]]
                ordered=selector(best,eligible,history)
                if sorted(pm["fingerprint"]for p,pm in ordered)!=sorted(pm["fingerprint"]for p,pm in eligible):raise Refusal("selector suppressed or duplicated eligible pass")
                owners={m["fingerprint"]:(p,m)for p,m in eligible}
                eligible=[owners[m["fingerprint"]]for _,m in ordered]
            p,pm=eligible[0];t=time.perf_counter_ns();cm=None;decision="rejected";reason="pass_refused";ch=None;cs=None;cf=None
            candidate=None;cert=None;proof_stats=None
            try:
                candidate=p.transform(json.loads(canonical(best)))
                if type(candidate)is dict and "circuit"in candidate:candidate=candidate["circuit"]
                validate(candidate);cm=metric(candidate);ch=digest(candidate)
                if not strict_pareto(s["best_metric"],cm):reason="no_strict_pareto"
                else:
                    cert=certify(source,candidate,prior_certificate=prior,trusted_prior_sha256=prior_sha,limits=proof_limits)
                    if cert.get("passed") is not True:raise Refusal("incremental proof refused")
                    if cert.get("source_sha256")!=s["source_sha256"] or cert.get("candidate_sha256")!=ch:raise Refusal("certificate source/candidate binding")
                    cs,cf=put_cert(directory,cert);put_circuit(directory,candidate);decision="accepted";reason="strict_pareto_exact";proof_stats={"counts":cert.get("counts"),"new_anf_work":cert.get("new_anf_work"),"logical_anf_work":cert.get("logical_anf_work")}
            except (ValueError,TypeError,RuntimeError,AssertionError)as exc:
                reason="proof_or_pass_refused";proof_stats={"exception":type(exc).__name__}
                decision="rejected";cs=None;cf=None
            e={"seq":len(s["events"])+1,"prev":prev,"input":bh,"input_metric":s["best_metric"],"pass":pm["name"],"fingerprint":pm["fingerprint"],"decision":decision,"reason":reason,"candidate_sha256":ch,"candidate_metric":cm,"certificate_sha256":cs,"certificate_file_sha256":cf,"output":ch if decision=="accepted"else bh,"output_metric":cm if decision=="accepted"else s["best_metric"],"output_file_sha256":file_sha(directory/(ch+".json.gz")) if decision=="accepted"else s["best_file_sha256"],"proof_stats":proof_stats,"selector_model_sha256":getattr(selector,"model_sha256",None),"selector_receipt":getattr(selector,"last",None)}
            e["hash"]=digest(e);s["events"].append(e);seen.add((bh,pm["fingerprint"]));prev=e["hash"]
            if decision=="accepted":
                s["best_sha256"]=ch;s["best_file_sha256"]=e["output_file_sha256"];s["best_metric"]=cm;s["certificate_sha256"]=cs;s["certificate_file_sha256"]=cf;best=candidate;prior=cert;prior_sha=cs;accepted+=1
            save(directory,s);made+=1;results.append({"pass":pm["name"],"decision":decision,"reason":reason,"elapsed_ns":time.perf_counter_ns()-t})
        historical={(r["input_sha256"],r["pass"]["fingerprint"]) for r in s["parent_receipt"]["records"] if r["reason"] in ("strict_pareto_exact","no_strict_pareto")}
        bh=s["best_sha256"]
        pending=[p.name for p,pm in manifest if (bh,pm["fingerprint"])not in seen and (bh,pm["fingerprint"])not in historical]
        blocked=[e["pass"]for e in s["events"]if e["input"]==bh and e["reason"]not in ("strict_pareto_exact","no_strict_pareto")]
        state="audit_only" if not external else "paused" if pending else "budget" if blocked else "converged"
        return {"state":state,"anchor":state_hash(s),"best_sha256":bh,"best_metric":s["best_metric"],"parent_receipt_sha256":s["parent_receipt_sha256"],"parent_attempts":len(s["parent_receipt"]["records"]),"r4_attempts":len(s["events"]),"new_attempts":made,"new_accepts":accepted,"pending":pending,"blocked":blocked,"trusted_anchor_reused":external,"artifact_parse_skipped":not need_parse,"validation_ns":validation_ns,"pass_runs":results,"historical_eligible_skips":len(historical)}

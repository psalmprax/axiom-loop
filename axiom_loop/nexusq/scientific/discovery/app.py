"""Finite exact implicit equation discovery; verified sample relations only."""
from __future__ import annotations
from fractions import Fraction
from itertools import combinations, product
from math import comb
from pathlib import Path
import argparse, hashlib, importlib.util, json, os, time

SCHEMA="nexus.scientific.discovery.v1"
OPERATION="implicit_polynomial"
ROOT=Path(__file__).resolve().parent
PINS={"implicit_geometry":"a57e9b5cbd7a3c70812237b853dd5f003a08fad3ed16357dbdfe598e831d1dc3","implicit_geometry_verify":"7370521d46bd94f25635faf5d46000cf284f084b0aee432f376307e170e520a3"}
BLOCKS=("observations","adjudication","forward","replication")

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()

def _load(name):
    p=ROOT/(name+".py")
    if hashlib.sha256(p.read_bytes()).hexdigest()!=PINS[name]:
        raise ValueError("SCIENTIA-X source pin mismatch")
    spec=importlib.util.spec_from_file_location("_nexus_"+name,p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def _source():
    return hashlib.sha256((Path(__file__).read_bytes()+canonical(PINS))).hexdigest()

def validate(request):
    if type(request) is not dict or set(request)-{"schema","operation","degree","max_scope","dimensions",*BLOCKS} or any(k not in request for k in ("schema","operation","degree","max_scope",*BLOCKS)):
        raise ValueError("request keys")
    if request["schema"]!=SCHEMA or request["operation"]!=OPERATION:raise ValueError("unsupported operation")
    d,s=request["degree"],request["max_scope"]
    if type(d) is not int or not 1<=d<=3 or type(s) is not int or not 1<=s<=3:raise ValueError("degree/scope")
    width=None;seen=set();blocks={}
    for name in BLOCKS:
        b=request[name]
        if type(b) is not list or not 4<=len(b)<=256:raise ValueError("block count")
        rows=[]
        for row in b:
            if type(row) is not list:raise ValueError("row shape")
            if width is None:width=len(row)
            if not 1<=width<=6 or len(row)!=width:raise ValueError("row shape")
            out=[]
            for q in row:
                if type(q) not in (int,str) or (type(q) is str and len(q)>32):raise ValueError("exact rational required")
                v=Fraction(q)
                if type(q) is str and str(v)!=q:raise ValueError("noncanonical rational")
                if max(v.numerator.bit_length(),v.denominator.bit_length())>40:raise ValueError("coordinate bound")
                out.append(v)
            t=tuple(out)
            if t in seen:raise ValueError("duplicate or intersecting blocks")
            seen.add(t);rows.append(t)
        blocks[name]=rows
    if s>width or len(blocks["observations"])<comb(s+d,d)+4:raise ValueError("underdetermined chart")
    dims=request.get("dimensions")
    if dims is not None:
        if type(dims) is not list or len(dims)!=width or type(dims[0]) is not list or not 1<=len(dims[0])<=7:raise ValueError("dimension shape")
        if any(type(x) is not list or len(x)!=len(dims[0]) or any(type(v) is not int or abs(v)>16 for v in x) for x in dims):raise ValueError("dimension shape")
    return blocks,d,s,dims,width

def terms(n,d):
    return sorted((e for e in product(range(d+1),repeat=n) if sum(e)<=d),key=lambda e:(sum(e),tuple(-x for x in e)))
def monomial(row,e):
    v=Fraction(1)
    for x,k in zip(row,e):v*=x**k
    return v

def baseline(rows,d,s):
    """Conventional full exact rational Vandermonde RREF, independently built."""
    charts=[];operations=0;cells=0
    for k in range(1,s+1):
        for scope in combinations(range(len(rows[0])),k):
            basis=terms(k,d);a=[[monomial([row[i] for i in scope],e) for e in basis] for row in rows]
            cells+=len(a)*len(basis);piv=[];r=0
            for j in range(len(basis)):
                q=next((i for i in range(r,len(a)) if a[i][j]),None)
                if q is None:continue
                a[q],a[r]=a[r],a[q];z=a[r][j];a[r]=[v/z for v in a[r]];operations+=len(basis)
                for i in range(r+1,len(a)):
                    z=a[i][j]
                    if z:a[i]=[x-z*y for x,y in zip(a[i],a[r])];operations+=2*len(basis)
                piv.append(j);r+=1
                if r==len(a):break
            ranks=[sum(sum(basis[j])<=v for j in piv) for v in range(1,d+1)]
            charts.append({"scope":list(scope),"graded_ranks":ranks})
    return charts,{"rational_scalar_ops":operations,"matrix_cells":cells}

def dimensionally_homogeneous(record,dims):
    if dims is None:return True
    dimensions={tuple(sum(e[i]*dims[i][k] for i in range(len(e))) for k in range(len(dims[0]))) for e,c in record}
    return len(dimensions)==1

def run(request, checkpoint=None):
    """Return verified receipt, or raise on invalid/uncertifiable inputs."""
    start_ns=time.perf_counter_ns()
    blocks,d,s,dims,width=validate(request)
    source=_source();query=digest(request)
    model=_load("implicit_geometry");verifier=_load("implicit_geometry_verify")
    cache=None
    if checkpoint is not None:
        if type(checkpoint) is not dict or set(checkpoint)!={"schema","request_sha256","source_sha256","certificate"} or checkpoint["schema"]!="nexus.scientific.discovery-checkpoint.v1" or checkpoint["request_sha256"]!=query or checkpoint["source_sha256"]!=source:raise ValueError("stale/malformed checkpoint")
        cache=checkpoint["certificate"]
    t=time.perf_counter_ns()
    cert=cache if cache is not None else model.discover(blocks["observations"],degree=d,max_scope=s)
    discover_ns=time.perf_counter_ns()-t
    if type(cert) is not dict or type(cert.get("degree")) is not int or type(cert.get("max_scope")) is not int or cert["degree"]!=d or cert["max_scope"]!=s:raise ValueError("certificate bound mismatch")
    t=time.perf_counter_ns()
    replay=verifier.verify(cert,blocks["observations"],adjudication=blocks["adjudication"],forward=blocks["forward"],replication=blocks["replication"])
    verify_ns=time.perf_counter_ns()-t
    t=time.perf_counter_ns();reference,metrics=baseline(blocks["observations"],d,s);baseline_ns=time.perf_counter_ns()-t
    if reference!=[{k:c[k] for k in ("scope","graded_ranks")} for c in cert["charts"]]:raise ArithmeticError("independent exact rational chart rank discrepancy")
    t=time.perf_counter_ns()
    result=[]
    for status,record in zip(replay["relations_status"],cert["generators"],strict=True):
        # Re-evaluate the exact witness independently, including every held-out row.
        pass_exact={name:all(sum((int(c)*monomial(row,e) for e,c in record),Fraction(0))==0 for row in rows) for name,rows in blocks.items()}
        pass_exact["train"]=pass_exact.pop("observations")
        if pass_exact!=status["passes"]:raise ArithmeticError("exact independent witness discrepancy")
        dim_ok=dimensionally_homogeneous(record,dims)
        result.append({"terms":record,"passes":pass_exact,"dimension_homogeneous":dim_ok,"admitted":all(pass_exact.values()) and dim_ok})
    witness_ns=time.perf_counter_ns()-t
    admitted=sum(r["admitted"] for r in result)
    proof={"request_sha256":query,"source_pins":PINS,"certificate":cert,"replay":replay,"rank_reference":reference}
    return {"schema":SCHEMA,"operation":OPERATION,"source_sha256":source,"backend":"SCIENTIA-X implicit_geometry_v2 + independent exact checker + rational RREF","scope":"finite exact local polynomial chart spaces, separate held-out rows; not a universal law proof","verified":True,"status":"admitted" if admitted else "abstained",
        "metrics":{"admitted":admitted,"candidates":len(result),"discovery_ns":discover_ns,"verification_ns":verify_ns,"baseline_ns":baseline_ns,"witness_ns":witness_ns,"total_ns":time.perf_counter_ns()-start_ns,"checkpoint_reused":cache is not None,**(cert["resources"] if cache is None else {"charts":len(cert["charts"]),"historical_discovery_counters_replayed":False}),**metrics},
        "exact_result":result,"proof":proof}

def checkpoint_for(result):
    return {"schema":"nexus.scientific.discovery-checkpoint.v1","request_sha256":result["proof"]["request_sha256"],"source_sha256":result["source_sha256"],"certificate":result["proof"]["certificate"]}

def strict_json(path):
    if path.stat().st_size>8_000_000:raise ValueError("input byte cap")
    def pairs(xs):
        a={}
        for k,v in xs:
            if k in a:raise ValueError("duplicate JSON key")
            a[k]=v
        return a
    return json.loads(path.read_text(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def save(path,data):
    import tempfile
    fd,p=tempfile.mkstemp(prefix=".nexus-discovery-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as s:s.write(canonical(data)+b"\n");s.flush();os.fsync(s.fileno())
        os.replace(p,path)
        dfd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(dfd)
        finally:os.close(dfd)
    finally:
        if os.path.exists(p):os.unlink(p)
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--input",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);parser.add_argument("--checkpoint",type=Path)
    a=parser.parse_args()
    if len({p.resolve() for p in (a.input,a.output,a.checkpoint) if p is not None})!=(3 if a.checkpoint else 2):raise ValueError("distinct input/output/checkpoint paths required")
    r=strict_json(a.input)
    if a.checkpoint:
        import fcntl
        with open(str(a.checkpoint)+".lock","a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            c=strict_json(a.checkpoint) if a.checkpoint.exists() else None
            receipt=run(r,c);save(a.output,receipt)
            if c is None:save(a.checkpoint,checkpoint_for(receipt))
    else:save(a.output,run(r))
if __name__=="__main__":main()

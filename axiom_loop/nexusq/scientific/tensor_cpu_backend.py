"""Bounded JSON-dispatch host backend for exact geometry contraction/inference.
No network, training, physical quantum execution or arbitrary code input.
"""
from pathlib import Path
import ctypes as C
import hashlib,json,time,argparse

MAX=1_000_000
N=64;B=512;CAP=4104
I=C.c_int32;U=C.c_uint32;L=C.c_int64
PI=C.POINTER(I);PL=C.POINTER(L)
OPS={"gtc.matrix_exact","gtc.scientific_inference"}
SCHEMA="nexus.scientific.result.v1"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
class Info(C.Structure):
    _fields_=[(x,U) for x in ("version","route","rows","cols","classes","nnz","plan_words","dense_products","routed_products","expected_reuses")]+[("setup_probes",C.c_uint64)]
assert C.sizeof(Info)==48
def matrix(a,mmax,nmax):
    if type(a) is not list or not 1<=len(a)<=mmax or any(type(r) is not list or not 1<=len(r)<=nmax for r in a):raise ValueError("matrix shape")
    n=len(a[0])
    if any(len(r)!=n or any(type(v) is not int or abs(v)>MAX for v in r) for r in a):raise ValueError("matrix integer domain")
    return len(a),n,[v for r in a for v in r]
def oracle(w,x):
    return [[sum(a*b for a,b in zip(row,v)) for row in w] for v in x]
def reconstruct(plan):
    magic,version,route,m,n,k,nnz,total=plan[:8];assert magic==0x47544331 and version==1 and total==len(plan)
    d=plan[8:]
    if route==0:return [d[i*n:(i+1)*n] for i in range(m)]
    basis=d[2*m:]
    if route==1:rows=[basis[i*n:(i+1)*n] for i in range(k)]
    elif route==2:
        off=basis[:k+1];xy=basis[k+1:];rows=[[0]*n for _ in range(k)]
        for i in range(k):
            for j in range(off[i],off[i+1]):rows[i][xy[2*j]]=xy[2*j+1]
    else:raise ValueError("route")
    return [[v*d[2*i+1] for v in rows[d[2*i]]] for i in range(m)]
class Backend:
    def __init__(self,library,source):
        self.library=Path(library).resolve();self.source=Path(source).resolve()
        self.source_sha=sha(self.source);self.artifact_sha=sha(self.library)
        self.cpu_source_sha=sha(self.source.with_name("geometry_cpu.rs"))
        self.lib=C.CDLL(str(self.library))
        specs={"nx_geo_prepare":[U,U,PI,U,U,PI,U,C.POINTER(Info)],
               "nx_geo_verify":[PI,U,PI,U],"nx_geo_execute":[PI,U,PI,U,U,PL,U],
               "nx_geo_dense":[U,U,PI,U,PI,U,U,PL,U],
               "nx_geo_dense_cpu":[U,U,PI,U,PI,U,U,PL,U,U],
               "nx_geo_execute_cpu":[PI,U,PI,U,U,PL,U,U],
               "nx_geo_cpu_features":[]}
        for name,args in specs.items():
            f=getattr(self.lib,name);f.argtypes=args;f.restype=C.c_int
        self.lib.nx_geo_cpu_features.restype=U
        self.cpu_features=int(self.lib.nx_geo_cpu_features())
    def buffers(self,weights,inputs):
        m,n,w=matrix(weights,N,N);b,c,x=matrix(inputs,B,N)
        if c!=n:raise ValueError("contraction dimensions")
        return m,n,b,(I*len(w))(*w),(I*len(x))(*x),(L*(m*b))(),(L*(m*b))()
    def prepare(self,m,n,b,w):
        t=time.perf_counter_ns();p=(I*CAP)();i=Info()
        if self.lib.nx_geo_prepare(m,n,w,len(w),b,p,len(p),C.byref(i)):raise ValueError("native plan refused")
        plan=(I*i.plan_words)(*p[:i.plan_words])
        return plan,i,time.perf_counter_ns()-t
    def dense(self,m,n,b,w,x,y):
        if self.lib.nx_geo_dense(m,n,w,len(w),x,len(x),b,y,len(y)):raise ValueError("dense execution refused")
    def execute(self,p,b,x,y):
        if self.lib.nx_geo_execute(p,len(p),x,len(x),b,y,len(y)):raise ValueError("geometry execution refused")
    def layer(self,weights,inputs,*,reference=True):
        t0=time.perf_counter_ns();m,n,b,w,x,y,z=self.buffers(weights,inputs)
        # Known one-shot/small-reuse workloads bypass discovery completely.
        if b<4:
            p=None;setup=0;certificate_ns=0
            i=Info(1,0,m,n,m,sum(v!=0 for row in weights for v in row),m*n,m*n,m*n,b,0)
        else:
            p,i,setup=self.prepare(m,n,b,w)
            t=time.perf_counter_ns()
            if self.lib.nx_geo_verify(p,len(p),w,len(w)) or reconstruct(list(p))!=weights:raise ArithmeticError("exact reconstruction witness failed")
            certificate_ns=time.perf_counter_ns()-t
        t=time.perf_counter_ns()
        # Use incumbent directly on short/low-work/CSR routes; do not incur
        # feature-dispatch overhead where the measured crossover loses.
        accelerated=bool(self.cpu_features&1 and n>=16 and i.route!=2 and b*n*(m if i.route==0 else i.classes)>=4096)
        if accelerated:
            if i.route==0:
                status=self.lib.nx_geo_dense_cpu(m,n,w,len(w),x,len(x),b,y,len(y),2)
            else:
                status=self.lib.nx_geo_execute_cpu(p,len(p),x,len(x),b,y,len(y),2)
            if status:raise ValueError("required CPU execution refused")
        elif i.route==0:self.dense(m,n,b,w,x,y)
        else:self.execute(p,b,x,y)
        execute_ns=time.perf_counter_ns()-t
        t=time.perf_counter_ns();self.dense(m,n,b,w,x,z);baseline_ns=time.perf_counter_ns()-t
        exact=[list(y[k*m:(k+1)*m]) for k in range(b)]
        if list(y)!=list(z) or (reference and exact!=oracle(weights,inputs)):raise ArithmeticError("independent exact result mismatch")
        validation_ns=time.perf_counter_ns()-t
        metrics={k:int(getattr(i,k)) for k,_ in Info._fields_}
        metrics.update(route_name=("dense","projective_dense","projective_sparse")[i.route],
                       setup_ns=setup,certificate_ns=certificate_ns,execution_ns=execute_ns,
                       matched_dense_ns=baseline_ns,validation_ns=validation_ns,total_verified_ns=time.perf_counter_ns()-t0,
                       dense_weight_bytes=4*m*n,plan_storage_bytes=4*m*n if p is None else 4*len(p),temporary_plan_capacity_bytes=0 if p is None else 4*CAP,
                       input_bytes=4*n*b,output_bytes=8*m*b,
                       exact_outputs=m*b,no_approximation=True,cpu_feature_mask=self.cpu_features,
                       cpu_route="avx2" if accelerated else "incumbent_scalar")
        proof={"weight_sha256":digest(weights),"input_sha256":digest(inputs),"plan_sha256":digest(weights) if p is None else digest(list(p)),
               "output_sha256":digest(exact),"exact_reconstruction":True,"identity_dense_bypass":p is None,"matched_dense":True,
               "independent_python_integer_oracle":reference}
        return exact,metrics,proof
    def dispatch(self,operation,params,input_sha256=None):
        base=dict(schema=SCHEMA,operation=operation,source_sha256=self.source_sha,backend="rust-exact-projective-row-cpu",
                  scope="bounded host ideal exact integer contraction, no physical quantum or general AI claim")
        try:
            if operation not in OPS or type(params) is not dict:raise ValueError("operation")
            if input_sha256 is not None and (type(input_sha256) is not str or input_sha256!=digest(params)):raise ValueError("input identity mismatch")
            if operation=="gtc.matrix_exact":
                if set(params)!={"weights","inputs"}:raise ValueError("parameter schema")
                result,metrics,proof=self.layer(params["weights"],params["inputs"])
            else:
                if set(params)!={"weights1","weights2","inputs"}:raise ValueError("inference schema")
                hidden,a,p=self.layer(params["weights1"],params["inputs"])
                relu=[[max(0,x) for x in row] for row in hidden]
                logits,b,q=self.layer(params["weights2"],relu)
                result={"logits":logits,"classes":[row.index(max(row)) for row in logits]}
                metrics={"layer1":a,"layer2":b}
                proof={"layers":[p,q],"relu":"exact integer","classification":"argmax first on tie","output_sha256":digest(result)}
            proof.update(artifact_sha256=self.artifact_sha,input_sha256=digest(params),wrapper_source_sha256=sha(__file__),cpu_source_sha256=self.cpu_source_sha)
            return {**base,"verified":True,"status":"passed","metrics":metrics,"exact_result":result,"proof":proof}
        except (ValueError,TypeError,ArithmeticError,OverflowError) as e:
            return {**base,"verified":False,"status":"refused","metrics":{},"exact_result":None,"proof":{"reason":str(e)}}

def dispatch(operation,params,library=None,source=None,input_sha256=None):
    root=Path(__file__).resolve().parent
    return Backend(library or root/"libgeometry.so",source or root/"rust/geometry.rs").dispatch(operation,params,input_sha256)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("request",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--library",type=Path);p.add_argument("--source",type=Path);a=p.parse_args()
    from axiom_loop.nexusq.scientific_dispatch import read_json,atomic_json
    # Refuse path alias/hard-link attacks before any output mutation.
    for source in (a.request,a.library,a.source):
        if source is not None and (a.output.resolve()==source.resolve() or (a.output.exists() and source.exists() and a.output.samefile(source))):
            raise SystemExit("output aliases protected input")
    if a.output.is_symlink():raise SystemExit("symlink output refused")
    data=read_json(a.request,cap=4*1024*1024)
    if type(data) is not dict or set(data)!={"operation","params","input_sha256"}:raise SystemExit("request schema")
    out=dispatch(data["operation"],data["params"],a.library,a.source,data["input_sha256"])
    atomic_json(a.output,out)

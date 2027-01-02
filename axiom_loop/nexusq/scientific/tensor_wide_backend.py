"""Explicit R10 wide exact matrix sidecar. Host native CPU; no GPU/QPU claim."""
from pathlib import Path
import argparse,ctypes as C,hashlib,json,time
I=C.c_int32;U=C.c_uint32;L=C.c_int64;S=C.c_int16
OPS={'gtc.matrix_exact_wide','gtc.scientific_inference_wide'}
MAX=1_000_000;N=256;B=512
class Info(C.Structure):
    _fields_=[(x,U) for x in ('version','rows','cols','batch','route','packed_cols','workspace_words','required_words','cpu_features','reserved')]+[(x,C.c_uint64) for x in ('max_dot_abs','products')]
assert C.sizeof(Info)==56
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def matrix(value,mmax,nmax=N):
    if type(value) is not list or not 1<=len(value)<=mmax or any(type(r) is not list or not 1<=len(r)<=nmax for r in value):raise ValueError('matrix dimensions')
    n=len(value[0]);
    if any(len(r)!=n or any(type(v) is not int or abs(v)>MAX for v in r) for r in value):raise ValueError('matrix integer domain')
    return len(value),n,[v for r in value for v in r]
def exact(w,x):return [[sum(a*b for a,b in zip(u,v)) for u in w] for v in x]
class Backend:
    def __init__(self,library,source):
        self.library=Path(library).resolve();self.source=Path(source).resolve();self.lib=C.CDLL(str(self.library));self.artifact_sha=sha(self.library);self.source_sha=sha(self.source)
        self.lib.nx_wide_matmul.argtypes=[U,U,U,C.POINTER(I),U,C.POINTER(I),U,C.POINTER(L),U,C.POINTER(S),U,U,C.POINTER(Info)];self.lib.nx_wide_matmul.restype=C.c_int
        self.lib.nx_wide_features.restype=U
    def layer(self,weights,inputs):
        start=time.perf_counter_ns();m,n,w=matrix(weights,N);b,c,x=matrix(inputs,B)
        if c!=n:raise ValueError('contraction dimensions')
        ws=(I*len(w))(*w);xs=(I*len(x))(*x);y=(L*(m*b))();scalar=(L*(m*b))();info=Info();baseline=Info();features=self.lib.nx_wide_features()
        # Avoid allocating temporary workspace when the conservative exact
        # precision or reuse proof cannot admit the packed route at all.
        aw=max(abs(v) for v in w);ax=max(abs(v) for v in x);stride=(n+15)//16*16
        cap=(m+b)*stride if features&1 and n>=16 and m*n*b>=8192 and aw<=32767 and ax<=32767 and n*aw*ax<=2**31-1 else 0
        workspace=(S*cap)();setup=time.perf_counter_ns()-start
        args=(m,n,b,ws,len(ws),xs,len(xs));t=time.perf_counter_ns()
        if self.lib.nx_wide_matmul(*args,y,len(y),workspace,cap,0,C.byref(info))!=0:raise ValueError('native execution refused')
        execution=time.perf_counter_ns()-t;t=time.perf_counter_ns()
        if self.lib.nx_wide_matmul(*args,scalar,len(scalar),None,0,1,C.byref(baseline))!=0:raise ArithmeticError('native scalar oracle refused')
        result=[list(y[j*m:(j+1)*m]) for j in range(b)]
        if list(y)!=list(scalar) or result!=exact(weights,inputs):raise ArithmeticError('independent exact result mismatch')
        verify=time.perf_counter_ns()-t;met={k:int(getattr(info,k)) for k,_ in Info._fields_}
        met.update(route_name={1:'scalar-i64',2:'avx2-i32-i64',3:'avx2-packed-i16-exact'}[info.route],setup_ns=setup,execution_ns=execution,verification_ns=verify,total_verified_ns=time.perf_counter_ns()-start,temporary_workspace_bytes=2*cap,exact_outputs=m*b)
        proof={'weights_sha256':digest(weights),'inputs_sha256':digest(inputs),'output_sha256':digest(result),'scalar_verified':True,'python_integer_oracle':True,'packed_bound_verified':info.route!=3 or n*aw*ax<=2**31-1,'no_approximation':True}
        return result,met,proof
    def dispatch(self,operation,params,input_sha256):
        base={'schema':'nexus.scientific.result.v1','operation':operation,'source_sha256':self.source_sha,'backend':'rust-wide-exact-cpu','scope':'bounded integer host CPU computation; no quantum hardware or general AI claim'}
        try:
            if operation not in OPS or type(params) is not dict or type(input_sha256) is not str or input_sha256!=digest(params):raise ValueError('operation/descriptor identity')
            if operation=='gtc.matrix_exact_wide':
                if set(params)!={'weights','inputs'}:raise ValueError('parameter schema')
                result,metrics,proof=self.layer(params['weights'],params['inputs'])
            else:
                if set(params)!={'weights1','weights2','inputs'}:raise ValueError('inference schema')
                h,a,p=self.layer(params['weights1'],params['inputs']);relu=[[max(0,v) for v in row] for row in h];logits,b,q=self.layer(params['weights2'],relu);result={'logits':logits,'classes':[r.index(max(r)) for r in logits]};metrics={'layer1':a,'layer2':b};proof={'layers':[p,q],'relu':'exact','classification':'first argmax','output_sha256':digest(result)}
            proof.update(artifact_sha256=self.artifact_sha,wrapper_source_sha256=sha(__file__),input_sha256=input_sha256)
            return {**base,'verified':True,'status':'passed','metrics':metrics,'exact_result':result,'proof':proof}
        except (ValueError,TypeError,ArithmeticError,OverflowError) as e:return {**base,'verified':False,'status':'refused','metrics':{},'exact_result':None,'proof':{'reason':str(e)}}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('request',type=Path);p.add_argument('output',type=Path);p.add_argument('--library',type=Path,required=True);p.add_argument('--source',type=Path,required=True);a=p.parse_args()
    from axiom_loop.nexusq.scientific_dispatch import read_json,atomic_json
    for protected in (a.request,a.library,a.source):
        if a.output.resolve()==protected.resolve() or (a.output.exists() and protected.exists() and a.output.samefile(protected)):
            raise SystemExit("output aliases protected input")
    if a.output.is_symlink():raise SystemExit("symlink output refused")
    data=read_json(a.request,cap=8*1024*1024)
    if type(data) is not dict or set(data)!={"operation","params","input_sha256"}:raise SystemExit("request schema")
    out=Backend(a.library,a.source).dispatch(data["operation"],data["params"],data["input_sha256"]);atomic_json(a.output,out);return 0 if out["verified"] else 2
if __name__=='__main__':raise SystemExit(main())

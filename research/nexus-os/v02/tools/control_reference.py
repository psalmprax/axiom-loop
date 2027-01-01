"""Independent executable oracle for bounded native NQL control."""
import argparse,ctypes as C,random,json,time,hashlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--library",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
class Result(C.Structure):
    _fields_=[("version",C.c_uint32),("argc",C.c_uint32),("operations",C.c_uint32),("iterations",C.c_uint32),("value",C.c_int64)]
lib=C.CDLL(str(a.library.resolve()));f=lib.nx_eval_control
f.argtypes=[C.c_char_p,C.c_uint32,C.POINTER(C.c_int64),C.c_uint32,C.POINTER(Result)];f.restype=C.c_int
def call(src,vals,want,iterations=None):
    v=src.encode("ascii");arg=(C.c_int64*len(vals))(*vals);r=Result(99,99,99,99,-987)
    code=f(v,len(v),arg,len(vals),C.byref(r))
    if type(want) is tuple:
        assert code==want[0] and (r.version,r.argc,r.operations,r.iterations,r.value)==(99,99,99,99,-987),(src,code,want)
    else:
        assert code==0 and (r.version,r.argc,r.value)==(1,len(vals),want),(src,code,want,r.value)
        assert r.iterations==iterations
    return r.operations if code==0 else 0
rng=random.Random(202701101403);n=ops=iters=0;t=time.perf_counter()
s="control fn f(n:int,a:int,b:int)->int{var z:int=b;for i:int in 0..n{if i<3{set z=z+a*i;}else{set z=z-i;}}return z;}"
for _ in range(1200):
    v,a0,b=[rng.randrange(0,20),rng.randrange(-99,100),rng.randrange(-99,100)]
    z=b
    for i in range(v):z=z+a0*i if i<3 else z-i
    ops+=call(s,[v,a0,b],z,v);n+=1;iters+=v
s="control fn f(n:int,m:int,a:int)->int{var z:int=0;for i:int in 0..n{for j:int in 0..m{let w:int=(i+j)*a;if w>=0{set z=z+w;}else{set z=z-w;}}}return z;}"
for _ in range(500):
    n0,m,a0=[rng.randrange(0,7),rng.randrange(0,7),rng.randrange(-19,20)]
    z=sum(abs((i+j)*a0) for i in range(n0) for j in range(m))
    total=n0+n0*m;ops+=call(s,[n0,m,a0],z,total);n+=1;iters+=total
s="control fn f(n:int)->int{var z:int=1;for i:int in 1..n+1{set z=z*i;}return z;}"
for v in range(0,21):
    import math
    ops+=call(s,[v],math.factorial(v),v);n+=1;iters+=v
neg=[
("control fn f(a:int)->int{return a/0;}",[1],5),
("control fn f(a:int)->int{return a/2;}",[3],5),
("control fn f(a:int)->int{return a+1;}",[2**63-1],5),
("control fn f(a:int)->int{return -a;}",[-2**63],5),
("control fn f(a:int)->int{set a=2;return a;}",[1],3),
("control fn f(a:int)->int{let x:int=1;set x=2;return x;}",[1],3),
("control fn f(a:int)->int{for i:int in 0..0{set i=2;}return a;}",[1],3),
("control fn f(a:int)->int{if a>0{let x:int=1;}else{let x:int=2;}return x;}",[1],3),
("control fn f(a:int)->int{if a>0{let x:int=1;}else{let x:int=z;}return a;}",[1],3),
("control fn f(a:int)->int{if a>0{let x:int=1;}else{let x:int=; }return a;}",[1],2),
("control fn f(a:int)->int{for i:int in 0..a{}return a;}",[65],4),
("control fn f(a:int)->int{for i:int in 0..a{}return a;}",[-1],4),
("control fn f(a:int)->int{for i:int in 0..64{for j:int in 0..64{}}return a;}",[1],4),
("control fn f(a:int)->int{return a;}",[],3),
("control fn f(a:int)->int{return a;}",[1,2],3),
("control fn f(a:int)->int{return a;} extra",[1],2),
("control fn f(a:int)->int{return "+("("*40)+"a"+(")"*40)+";}",[1],4),
("control fn f(a:rat)->int{return a;}",[1],2),
("control fn f(a:int,a:int)->int{return a;}",[1,2],3),
("control fn f(a:int)->int{return a\x00;}",[1],2),
]
for src,vals,err in neg:call(src,vals,(err,))
# Explicit active-only errors: typed skipped branch must not execute 3/0.
call("control fn f(a:int)->int{var x:int=3;if a!=0{set x=7;}else{set x=3/0;}return x;}",[1],7,0)
assert C.sizeof(Result)==24
a.output.write_text(json.dumps({"schema":"nexus.control-reference.v1","fresh_vectors":n,"arithmetic_comparisons":ops,"loop_iterations":iters,"invalid_controls":len(neg),"inactive_arithmetic_control":True,"output_unchanged_on_refusal":True,"abi_bytes":24,"elapsed_seconds":time.perf_counter()-t,"source_sha256":hashlib.sha256((Path(__file__).resolve().parents[1]/"rust/control.rs").read_bytes()).hexdigest()},indent=2)+"\n")
print(a.output.read_text())

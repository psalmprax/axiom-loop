import ctypes as C,random,json,time,argparse
from pathlib import Path
class Result(C.Structure):
    _fields_=[("version",C.c_uint32),("argc",C.c_uint32),("operations",C.c_uint32),("reserved",C.c_uint32),("value",C.c_int64)]
parser=argparse.ArgumentParser();parser.add_argument("--library",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);cli=parser.parse_args()
lib=C.CDLL(str(cli.library.resolve()));f=lib.nx_eval_parameterized
f.argtypes=[C.c_char_p,C.c_uint32,C.POINTER(C.c_int64),C.c_uint32,C.POINTER(Result)];f.restype=C.c_int
def call(src,args,want):
    b=src.encode("ascii");a=(C.c_int64*len(args))(*args);out=Result(99,99,99,99,-987)
    rc=f(b,len(b),a,len(args),C.byref(out))
    if want is None:assert rc!=0 and (out.version,out.argc,out.operations,out.reserved,out.value)==(99,99,99,99,-987)
    else:assert rc==0 and (out.version,out.argc,out.reserved,out.value)==(1,len(args),0,want)
    return out.operations
rng=random.Random(202701091337);t=time.perf_counter();n=0;ops=0
for _ in range(1200):
    a,b,c,d=[rng.randrange(-999,1000) for _ in range(4)]
    src="classical fn calc(a:int,b:int,c:int,d:int)->int{let u:int=a*b+c;let v:int=d-a;return (u-v)*(b+3);}"
    want=(a*b+c-(d-a))*(b+3);ops+=call(src,[a,b,c,d],want);n+=1
for _ in range(400):
    a,b=rng.randrange(-100000,100001),rng.randrange(1,1000)
    ops+=call("classical fn ratio(a:int,b:int)->int{return (a*b)/b;}",[a,b],a);n+=1
negative=[]
base="classical fn calc(a:int,b:int)->int{return a+b;}"
for src,args in [(base,[2]),(base,[1,2,3]),(base,[2**63-1,1]),(base,[-2**63,-1]),(base.replace("a+b","a/b"),[3,2]),(base.replace("a+b","a/b"),[3,0]),(base.replace("a+b","a*b"),[2**62,3]),(base.replace("a+b","-a"),[-2**63,1]),
                 (base.replace("b:int","a:int"),[1,2]),(base.replace("b:int","b:rat"),[1,2]),(base.replace("a+b","c"),[1,2]),(base+" extra",[1,2]),(base.replace("a+b","a+"+("(" * 30)+"b"+(")"*30)),[1,2]),(base.replace("a+b","a"+"+b"*100),[1,2]),(base.replace("a+b","a\0+b"),[1,2]),(base.replace("a+b","01"),[1,2])]:
    call(src,args,None);negative.append(src[:120])
assert C.sizeof(Result)==24
cli.output.write_text(json.dumps({"schema":"nexus.parameterized-test.v1","fresh_vectors":n,"operations":ops,"negative_controls":len(negative),"output_unchanged_on_refusal":True,"abi_bytes":24,"elapsed_seconds":time.perf_counter()-t,"source_sha256":__import__("hashlib").sha256((Path(__file__).resolve().parents[1]/"rust/parameterized.rs").read_bytes()).hexdigest()},indent=2)+"\n")
print(cli.output.read_text())

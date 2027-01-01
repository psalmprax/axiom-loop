"""Declared profiles, native capability ABI, independently certified lowering."""
import ctypes as C
import argparse
import itertools
import json
from pathlib import Path
import compiler_r9 as r
import compiler_backend as old

OPS=('H','X','Y','Z','S','SDG','T','TDG','CX','CZ','SWAP','CCX','CCZ')
NATIVE=('H','S','SDG','T','TDG','X','Z','CX')
class Gate(C.Structure):
    _fields_=[('op',C.c_uint8),('a',C.c_uint8),('b',C.c_uint8),('c',C.c_uint8)]
class Report(C.Structure):
    _fields_=[('width',C.c_uint32),('gates',C.c_uint32),('depth',C.c_uint32),('interactions',C.c_uint32)]

def load(lib):
    fn=C.CDLL(str(lib.resolve())).nx_target_admit
    fn.argtypes=[C.c_uint32,C.POINTER(Gate),C.c_uint32,C.POINTER(Gate),C.c_uint32,C.c_uint32,C.c_uint32,C.POINTER(Report)]
    fn.restype=C.c_int32
    assert C.sizeof(Gate)==4 and C.sizeof(Report)==16
    return fn

def native(fn,p,cap):
    def pack(rows):
        v=[]
        for op,*q in rows:v.append(Gate(OPS.index(op)+1,*(q+[0,0,0])[:3]))
        return (Gate*max(1,len(v)))(*v)
    g=pack(p.gates);a=pack(cap['native_operations'])
    out=Report(99,99,99,99)
    code=fn(cap['width'],g,len(p.gates),a,len(cap['native_operations']),cap['gate_limit'],cap['depth_limit'],C.byref(out))
    if code:
        assert (out.width,out.gates,out.depth,out.interactions)==(99,99,99,99)
        return code,None
    return code,{k:getattr(out,k) for k,_ in Report._fields_}

def profile(n,which):
    if which=='all_logical':gate_ops=OPS;edges=False
    elif which=='all_native_clifford_t':gate_ops=NATIVE;edges=False
    elif which=='line_native_clifford_t':gate_ops=NATIVE;edges=True
    else:raise ValueError(which)
    gates=[]
    for op in gate_ops:
        for q in itertools.permutations(range(n),old.ARITY[op]):
            if edges and len(q)>1 and abs(q[0]-q[1])!=1:continue
            gates.append([op,*q])
    return r.target(n,gates,64,64)

def main():
    a=argparse.ArgumentParser();a.add_argument('--library',required=True,type=Path);a.add_argument('--benchmark',required=True,type=Path);a.add_argument('--out',required=True,type=Path);args=a.parse_args()
    fn=load(args.library)
    rows=[]
    for item in json.loads(args.benchmark.read_text())['rows']:
        req=item['request'];p=old.Program.from_dict(item['result']['exact_result'])
        lowered=old.program(p,tuple(old.dl.lower_native(p.gates)))
        for which in ('all_logical','all_native_clifford_t','line_native_clifford_t'):
            cap=profile(p.width,which)
            # Fixed native Clifford+T capabilities receive actual lowering,
            # while logical capabilities receive selected native NQL gates.
            candidate=p if which=='all_logical' else lowered
            code,report=native(fn,candidate,cap)
            expected=r.admit_target(req,candidate.to_dict(),cap)
            assert bool(code==0)==expected['verified'],(item['case'],which,code,expected)
            if code==0:
                assert report['depth']==expected['metrics']['logical_depth']
                assert report['gates']==len(candidate.gates)
                assert report['interactions']==sum(len(g)>2 for g in candidate.gates)
            rows.append({'case':item['case'],'profile':which,'native_status':code,'native_report':report,
                         'candidate':candidate.to_dict(),'capability_sha256':cap['target_sha256'],'independent_admission':expected})
    data={'schema':'nexus.r9.target-abi-replay.v1','source_sha256':old.file_sha(Path(__file__)),
          'native_source_sha256':old.file_sha(Path(__file__).with_name('target_admit.rs')),'library_sha256':old.file_sha(args.library),
          'scope':'fixed declared capability profiles, exact lowered signed operator; no routing or hardware execution',
          'rows':rows}
    args.out.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    for p in ('all_logical','all_native_clifford_t','line_native_clifford_t'):
        subset=[r for r in rows if r['profile']==p];print(p,len(subset),sum(r['native_status']==0 for r in subset),'status:',{c:sum(r['native_status']==c for r in subset) for c in set(r['native_status'] for r in subset)})
if __name__=='__main__':main()

"""Freeze or recheck native challenger receipts against immutable R12 cases."""
import ctypes as C,json,sys
from pathlib import Path
class Result(C.Structure):_fields_=[('version',C.c_uint32),('kind',C.c_uint32),('count',C.c_uint32),('reserved',C.c_uint32),('values',C.c_int64*16)]
f=C.CDLL(str(Path(sys.argv[1]).resolve())).nx_eval_algorithm;f.argtypes=[C.c_char_p,C.c_size_t,C.POINTER(Result)];f.restype=C.c_uint32
rows=[]
for b in json.loads(Path(sys.argv[2]).read_bytes())['cases']:
 s=('algorithm opt-'+b['command']).encode();r=Result();assert f(s,len(s),C.byref(r))==0 and r.kind==b['kind']+7 and r.count==len(b['values']) and not r.reserved and r.version==1
 v=list(r.values[:r.count]);assert all(i==0 for i in r.values[r.count:]);assert (v==b['values'] if b['kind']!=5 else (v[0]<=b['values'][0] and v[3]<=b['values'][3])),(b,v)
 rows.append({'command':'opt-'+b['command'],'kind':r.kind,'values':v,'primary':b['primary']})
p=Path(sys.argv[3]);out={'schema':'nexus.r13.native-cases.v1','cases':rows}
if '--check' in sys.argv:assert json.loads(p.read_bytes())==out
else:p.write_text(json.dumps(out,indent=2)+'\n')
print('Verified',len(rows),'native challenger cases')

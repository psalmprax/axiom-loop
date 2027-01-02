"""Freeze or verify native sample receipts via unified host ABI. Independent math oracle runs separately."""
import ctypes as C,json,sys
from pathlib import Path
class Result(C.Structure):_fields_=[('version',C.c_uint32),('kind',C.c_uint32),('count',C.c_uint32),('reserved',C.c_uint32),('values',C.c_int64*16)]
lib=C.CDLL(str(Path(sys.argv[1]).resolve()));f=lib.nx_eval_algorithm;f.argtypes=[C.c_char_p,C.c_size_t,C.POINTER(Result)];f.restype=C.c_uint32
samples=['qft 2 1 0 1','qpe 3 3 8','grover 2 1 1 3','shor 15 2 4','vqe 1 4 2 1 -1000 3 500','qaoa 3 7','hhl 1 1 2 0']
stress=['qft 8 173 1 239','qpe 8 77 256','grover 6 6 1 63','shor 21 2 6','vqe 2 16 3 1 -1000 4 750 15 1250','qaoa 6 32767','hhl 2 3 1 4']
rows=[]
for i,s in enumerate(samples+stress):
 src=('algorithm '+s).encode();r=Result();assert f(src,len(src),C.byref(r))==0,(s);assert r.version==1 and r.kind==i%7+1 and not r.reserved
 rows.append({'command':s,'kind':r.kind,'values':list(r.values[:r.count]),'primary':i<7})
# independently fixed known mathematical answers for key simple examples
assert rows[0]['values'][:4]==[0,500000000,250000000,1000000000]
assert rows[1]['values'][:2]==[3,1000000000] and rows[2]['values'][4]==1000000000
assert rows[3]['values'][8:11]==[4,3,5] and rows[6]['values'][4]==625000000
p=Path(sys.argv[2]);out={'schema':'nexus.r12.native-cases.v1','cases':rows}
if '--check' in sys.argv:assert json.loads(p.read_bytes())==out
else:p.write_text(json.dumps(out,indent=2)+'\n')
print('Verified',len(rows),'unified cases')

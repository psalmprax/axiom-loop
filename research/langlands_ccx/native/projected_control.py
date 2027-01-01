"""Dirty-input, signed native projection witness; original kit pin required."""
from pathlib import Path
import sys,itertools,numpy as np,json,hashlib
kit=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
with kit.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()=="c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"
sys.path.insert(0,str(kit.parent))
import kickmix as km
c=[km.Circuit("X q888\nX q888\n"+x+"\n") for x in ["CCX q0 q1 q840\nCX q840 q841\nHMR q840 b0\nCCX q0 q1 q841","CX q840 q841\nHMR q840 b0\nCZ q0 q1 if b0"]]
c[0].to_file(str(out/"control-projected.kmb"),format="kmb")
w=km.array([km.q(i) for i in [0,1,840,841]])
grid=np.array(list(itertools.product([False,True],repeat=4)),dtype=bool).T;res=[]
for seed in [123,456]:
 vals=[]
 for item in c:
  s=km.Simulator(batch_size=16,seed=seed,counting_operations=True,debug_print=False)
  s.use_same_registers_as(item);s.write_across_shots(w,grid);s.do(item)
  vals.append([s.read_across_shots(w),s.read_phase_flipped_across_shots(),s.read_across_shots(km.array([km.b(0)])),s.operation_statistics().num_toffoli_like])
 assert all(np.array_equal(a,b) for a,b in zip(vals[0][:3],vals[1][:3]))
 res.append({"seed":seed,"shots":16,"old_T":int(vals[0][3]),"new_T":int(vals[1][3]),"equal":True})
(out/"control-projected-results.json").write_text(json.dumps(res,indent=2))

from pathlib import Path
import sys
import hashlib
import itertools,json
import numpy as np
kit=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/"r5-quantum/assets/contest/contest/kickmix/kickmix.so"
out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else Path(__file__).parent
out.mkdir(parents=True,exist_ok=True)
assert hashlib.file_digest(kit.open("rb"),"sha256").hexdigest()=="c66b3216c4029e0cdfd09054306aa0feadf53ab2f50c1164e37f752874e5005e"
sys.path.insert(0,str(kit.parent))
import kickmix as km
pairs={
 "cancel":("CCX q0 q1 q840\nSWAP q0 q2\nCCX q2 q1 q840","SWAP q0 q2"),
 "merge":("CCX q0 q1 q840\nCCX q0 q2 q840","CX q1 q2\nCCX q0 q2 q840\nCX q1 q2"),
 "fanout":("CCX q0 q1 q840\nSWAP q840 q841\nCCX q0 q1 q842","SWAP q840 q841\nCX q841 q842\nCCX q0 q1 q841\nCX q841 q842"),
 "sink":("CCX q0 q1 q840\nHMR q840 b0","HMR q840 b0\nCZ q0 q1 if b0"),
 "phase_merge":("CCZ q0 q1 q2\nCCZ q0 q1 q3","CX q2 q3\nCCZ q0 q1 q3\nCX q2 q3"),
 "mixed":("CCX q0 q1 q840\nCCZ q0 q1 q2","CZ q840 q2\nCCX q0 q1 q840\nCZ q840 q2")
}
wires=[0,1,2,3,840,841,842];grid=np.asarray(list(itertools.product((False,True),repeat=len(wires))),dtype=bool).T
rows=[]
for name,(old,new) in pairs.items():
 cs=[km.Circuit("X q888\nX q888\n"+x+"\n") for x in (old,new)]
 cs[0].to_file(str(out/f"control-{name}.kmb"),format="kmb")
 for seed in (123,456):
  obs=[]
  for c in cs:
   sim=km.Simulator(batch_size=grid.shape[1],seed=seed,debug_print=False,counting_operations=True)
   sim.use_same_registers_as(c)
   sim.write_across_shots(km.array([km.q(q) for q in wires]),grid)
   sim.do(c)
   value=sim.read_across_shots(km.array([km.q(q) for q in wires]))
   phase=sim.read_phase_flipped_across_shots()
   mask=sim.read_across_shots(km.array([km.b(0)])) if name=="sink" else np.zeros((1,grid.shape[1]),bool)
   obs.append((value,phase,mask,sim.operation_statistics().num_toffoli_like))
  assert all(np.array_equal(a,b) for a,b in zip(obs[0][:3],obs[1][:3]))
  assert obs[0][3]>obs[1][3]
  rows.append({"kind":name,"seed":seed,"shots":grid.shape[1],"old_T_total":int(obs[0][3]),"new_T_total":int(obs[1][3]),"matched_signed":True})
(out/"control-results.json").write_text(json.dumps(rows,sort_keys=True,indent=2))

"""100k-wire general Clifford circuit with 64 selected terminal readouts."""
import json,resource,time,math
from pathlib import Path
import numpy as np
from stabilizer_backend import VERSION,_execute
n=100000
selected=[i*1562 for i in range(64)]
Z=selected[:32];X=selected[32:];S=set(selected)
gates=[["H",0]]+[["CX",i-1,i]for i in range(1,n)]
flips=[int(i%3==0)for i in range(32)]
for i,q in enumerate(Z):
 if flips[i]:gates.append(["Y" if i%2 else "X",q])
 else:gates.append(["S" if i%2 else "SDG",q])
for i,q in enumerate(X):
 if i%2:gates.append(["S",q])
 gates.append(["H",q])
# Arbitrary additional Clifford operations on the unmeasured environment.
# They cannot change the measured subset's reduced density matrix.
for j in range(1,n-1,4):
 if j in S or j+1 in S:continue
 gates.extend([["H",j],["S",j+1],["CZ",j,j+1],["SWAP",j,j+1],["SDG",j],["CX",j,j+1]])
circuit={"version":VERSION,"qubits":n,"gates":gates,"measure":selected}
count={"shots":0,"violations":0,"latent_one":0};xones=np.zeros(32,dtype=np.int64)
def oracle(a):
 b=np.unpackbits(a,axis=1,bitorder="little")[:,:64]
 z=b[:,:32]^np.asarray(flips,dtype=np.uint8)[None,:]
 count["shots"]+=len(b);count["violations"]+=int(np.any(z!=z[:,0:1],axis=1).sum())
 count["latent_one"]+=int(z[:,0].sum());xones[:]+=b[:,32:].sum(axis=0,dtype=np.int64)
start=time.perf_counter();r=_execute(circuit,8192,2026123125,observer=oracle)
elapsed=time.perf_counter()-start
upper=1-math.exp(math.log(0.05)/8192) if count["violations"]==0 else None
result={"passed":r["mode"]=="certified-terminal-pauli" and count["violations"]==0 and bool(np.all((xones>0.45*8192)&(xones<0.55*8192))),
"scope":"general unitary Clifford simulation at 100k width, bounded 64 terminal measurement outputs; ideal/noiseless",
"oracle":count,"x_y_measurement_ones":xones.tolist(),"upper_one_sided_95_decimal":upper,"wall_seconds":elapsed,
"peak_rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,"backend_result":r}
Path(__file__).with_name("pauli100k-receipt.json").write_text(json.dumps(result,sort_keys=True,indent=2));print(json.dumps(result,sort_keys=True))
if not result["passed"]:raise SystemExit(1)

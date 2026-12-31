"""100k-wire ideal GHZ constraints, two independent measurement bases.

Error metric is a shot violating an exact stabilizer constraint, NOT physical
noise, global fidelity, or arbitrary Clifford+T accuracy.
"""
import argparse,json,math,resource,time
from pathlib import Path
import numpy as np
from stabilizer_backend import VERSION,_execute

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--basis",choices=["z","x"],required=True)
parser.add_argument("--qubits",type=int,default=100000)
parser.add_argument("--shots",type=int,default=8192)
parser.add_argument("--seed",type=int,default=20261231)
parser.add_argument("--out",type=Path,required=True)
args=parser.parse_args()
n=args.qubits
gates=[["H",0]]+[["CX",i-1,i]for i in range(1,n)]
if args.basis=="x":gates += [["H",i] for i in range(n)]
circuit={"version":VERSION,"qubits":n,"gates":gates,"measure":list(range(n))}
count={"shots":0,"violations":0,"first_bit_ones":0,"last_bit_ones":0,"all_zero":0,"all_one":0}
parity=np.array([i.bit_count()&1 for i in range(256)],dtype=np.uint8)
last_mask=(1<<(n%8))-1 if n%8 else 255
def oracle(a):
    s=a.shape[0];count["shots"]+=s
    allzero=~np.any(a,axis=1)
    allone=np.all(a[:,:-1]==255,axis=1)&(a[:,-1]==last_mask)
    count["all_zero"]+=int(allzero.sum())
    count["all_one"]+=int(allone.sum())
    count["first_bit_ones"]+=int((a[:,0]&1).sum())
    count["last_bit_ones"]+=int(((a[:,-1]>>((n-1)%8))&1).sum())
    if args.basis=="z":
        count["violations"]+=int((~(allzero|allone)).sum())
    else:
        count["violations"]+=int(parity[np.bitwise_xor.reduce(a,axis=1)].sum())
start=time.perf_counter()
r=_execute(circuit,args.shots,args.seed,observer=oracle)
elapsed=time.perf_counter()-start
# Bonferroni alpha=.025 per basis yields >=95% simultaneous coverage for
# the pair if independent shots are sampled. Exact one-sided zero-failure bound.
upper=1-math.exp(math.log(0.025)/args.shots) if count["violations"]==0 else None
marginals_nontrivial=all(0.45*args.shots < count[k] < 0.55*args.shots for k in ("first_bit_ones","last_bit_ones"))
result={"passed":count["violations"]==0 and upper is not None and upper<0.0005 and marginals_nontrivial,
        "benchmark":"single entangled nearest-neighbor tree GHZ preparation; ideal noiseless sampling",
        "basis":args.basis,"qubits":n,"shots":args.shots,
        "error_metric":"fraction of shots violating global Z equality" if args.basis=="z" else "fraction of shots violating even X parity",
        "oracle":count,"nontrivial_sample_marginals":marginals_nontrivial,
        "observed_error_decimal":count["violations"]/args.shots,
        "upper_one_sided_bonferroni_95_pair_decimal":upper,
        "target_error_decimal":0.0005,
        "wall_seconds":elapsed,"process_peak_rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
        "backend_result":r}
args.out.parent.mkdir(parents=True,exist_ok=True)
args.out.write_text(json.dumps(result,sort_keys=True,indent=2))
print(json.dumps(result,sort_keys=True),flush=True)
if not result["passed"]:raise SystemExit(1)

"""Audit the archived synthetic input under the original Kickmix simulator.
Input builder is archived R45 and independently regenerated to exact receipt.
This is a non-distribution diagnostic, not official score evidence.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import kickmix as km
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument("circuit",type=Path);a.add_argument("input",type=Path);a.add_argument("receipt",type=Path);args=a.parse_args()
    c=km.Circuit.from_file(str(args.circuit),format="kmb")
    v=np.fromfile(args.input,dtype="<u8")
    n,b=c.num_qubits,c.num_bits
    if len(v)!=n+b+1:raise ValueError("input length")
    bits=lambda a: ((a[:,None]>>np.arange(64,dtype=np.uint64))&1).astype(bool)
    initial=bits(v[:n]);mbuc=bits(v[n:n+b]);expect=bits(v[-1:])[0]
    q=km.array([km.q(i) for i in range(n)]);cb=km.array([km.b(i) for i in range(b)])
    sim=km.Simulator(batch_size=64,debug_print=False,counting_operations=True,seed=454501)
    sim.use_same_registers_as(c)
    sim.write_across_shots(q,initial);sim.write_across_shots(cb,mbuc)
    sim.do(c)
    mask=lambda x: sum(int(y)<<i for i,y in enumerate(x))
    phase=sim.read_phase_flipped_across_shots();val=(sim.read_across_shots(q)^initial).any(axis=0)
    raw=phase^expect
    row={"circuit_sha256":sha(args.circuit),"input_sha256":sha(args.input),"kickmix_sha256":sha(km.__file__),
        "shots":64,"sim_seed":454501,"restoration_errors":int(val.sum()),"raw_phase_errors":int(raw.sum()),
        "exclusive_phase_errors":int((raw&~val).sum()),"phase_bits":mask(phase),"expected_phase_bits":mask(expect),
        "restoration_failure_bits":mask(val),"raw_phase_failure_bits":mask(raw),
        "mean_toffoli_like":sim.operation_statistics().num_toffoli_like/64}
    args.receipt.write_text(json.dumps(row,indent=2)+"\n");print(row)
if __name__=="__main__":main()

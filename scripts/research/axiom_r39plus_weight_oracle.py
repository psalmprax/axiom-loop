"""Independent, fixed non-score DQI weight-stratified stress panel.

192 explicit legally correctable error words, with GF(2^12) arithmetic
implemented directly from polynomial 0x1053 and alpha=2; confirm the
entire field power table against the untouched official library. The
official simulator executes the raw KMB. This is not a DQI-distributed
score panel: every weight 0..35 is deliberately oversampled.
"""
import argparse,hashlib,json,random
from pathlib import Path
import numpy as np
import kickmix as km
from dqi import verify_submission_dqi as official
SEED=39004539
SIM_SEED=39004541
def mul(a,b):
    v=0
    while b:
        if b&1:v^=a
        a<<=1
        if a&4096:a^=0x1053
        b>>=1
    return v
def sha(p):
    with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def panel():
    f=km.GF2Field(12)
    anti=[1]
    for _ in range(4094):anti.append(mul(anti[-1],2))
    if f.primitive_element!=2 or len(set(anti))!=4095 or any(f.pow(2,i)!=x for i,x in enumerate(anti)):raise ArithmeticError("field mismatch")
    rng=random.Random(SEED)
    weights=list(range(36))*5+list(range(0,36,3))
    assert len(weights)==192
    n,m=70,4095
    syn=np.zeros((len(weights),n),dtype=np.int64);mbuc=np.zeros((len(weights),m),dtype=np.int64);expect=np.zeros(len(weights),bool);meta=[]
    for i,w in enumerate(weights):
        sites=rng.sample(range(m),w);vals=[rng.randrange(1,4096) for _ in sites]
        if i//36==1:kind="zero"
        elif i//36==2:
            kind="one-site"
            if sites:mbuc[i,sites[0]]=rng.randrange(1,4096)
        else:
            kind="uniform";mbuc[i]=[rng.randrange(4096) for _ in range(m)]
        for j,e in zip(sites,vals):
            for k in range(n):syn[i,k]^=mul(e,anti[((k+1)*j)%4095])
        expect[i]=sum((e&int(mbuc[i,j])).bit_count() for j,e in zip(sites,vals))%2==1
        meta.append({"index":i,"weight":w,"mask_kind":kind,"error_positions":sites,"error_values":vals,"expected_phase":bool(expect[i])})
    h=hashlib.sha256()
    for x in (syn,mbuc,expect):h.update(x.tobytes())
    return syn,mbuc,expect,meta,h.hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument("circuit",type=Path);a.add_argument("receipt",type=Path);args=a.parse_args()
    syn,mbuc,expect,meta,identity=panel()
    c=km.Circuit.from_file(str(args.circuit),format="kmb")
    spec=official.ProblemSpecDQI.benchmark_instance(num_shots=len(syn))
    sq,cb,anc=official.validate_registers(c,spec)
    qs,bs=km.array(sq),km.array(cb);q_in=official.to_bits(syn,spec.degree)
    sim=km.Simulator(batch_size=len(syn),debug_print=False,counting_operations=True,seed=SIM_SEED)
    sim.use_same_registers_as(c)
    sim.write_across_shots(qs,q_in);sim.write_across_shots(bs,official.to_bits(mbuc,spec.degree));sim.do(c)
    phase=sim.read_phase_flipped_across_shots();q_diff=sim.read_across_shots(qs)^q_in;junk=sim.read_across_shots(anc)
    val=q_diff.any(axis=0)|junk.any(axis=0);raw=phase^expect
    for i,r in enumerate(meta):
        r.update(syndrome_diff=int(q_diff[:,i].sum()),scratch_junk=int(junk[:,i].sum()),phase_observed=bool(phase[i]),value_error=bool(val[i]),raw_phase_error=bool(raw[i]))
    row={"circuit_sha256":sha(args.circuit),"panel_sha256":identity,"kickmix_sha256":sha(km.__file__),
        "verifier_sha256":sha(official.__file__),"seed":SEED,"sim_seed":SIM_SEED,"shots":len(meta),
        "value_errors":int(val.sum()),"raw_phase_errors":int(raw.sum()),"exclusive_phase_errors":int((raw&~val).sum()),
        "mean_toffoli_like":sim.operation_statistics().num_toffoli_like/len(meta),"rows":meta}
    args.receipt.write_text(json.dumps(row,separators=(",",":"))+"\n");print({k:v for k,v in row.items() if k!="rows"})
if __name__=="__main__":main()

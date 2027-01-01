"""Recompute deterministic output digests and independent phase/support checks.
Timings are observations, not a portable pass/fail criterion."""
import json
from pathlib import Path
import numpy as np
from axiom_loop.vqc.factorized import TemplateBank
from benchmark import workloads,COPIES,N,SEED,digest,oracle_checks

def main():
    raw=json.loads((Path(__file__).parent/'evidence'/'benchmark.json').read_text())
    assert raw['schema']=='nexus-vqc-v3-benchmark-1'
    assert raw['seed']==SEED
    assert len(raw['workloads'])==len(list(workloads()))
    for receipt,(name,gates,basis) in zip(raw['workloads'],workloads()):
        bank=TemplateBank(); bank.add(N,gates,COPIES,basis)
        t,p,copies=bank.jobs[0]
        assert receipt['workload']==name and receipt['slots']==bank.active==10_000_000
        assert receipt['rank']==p.rank and receipt['mode']==p.mode
        assert receipt['component_sizes']==[len(qs) for qs,_ in t.components]
        tape=np.random.default_rng(SEED).bit_generator.random_raw(copies)
        a=bank.sample(0,tape)
        b=bank.sample_random(0,np.random.default_rng(SEED))
        assert digest(a)==receipt['same_tape_sha256']
        assert digest(b)==receipt['compact_same_tape_sha256']
        assert a.nbytes==b.nbytes==receipt['materialized_output_bytes']
        constraints,dev=oracle_checks(p,t,gates,basis,[a,b])
        assert constraints==receipt['verified_constraints']
        assert receipt['verified_stabilizer_generators']==N
        print(name,'exact digests and independent phase/support checks passed')
if __name__=='__main__':main()

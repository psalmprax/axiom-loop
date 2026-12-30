"""Check actual norm-zero payment hook for original and source-level adapted
public20 refit. This is supplementary component validation, not a full build.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
import kickmix as km
def run(harness,hook,adapter,out):
    sys.path[:0]=[str(harness),str(hook),str(adapter)]
    import verify_consuming as v
    import norm_zero_payment as nz
    import public20 as base
    import public20_refit as refit
    prior=v.public;orig=prior.inverse_six_deferred
    rows={}
    for label,fn in [('original',orig),('hook-adapted-refit',refit.inverse_six_deferred)]:
        b=km.CircuitBuilder();b.set_max_qubits(12)
        x=b.create_quantum_register(6,'x');p=b.create_classical_register(1,'probe')
        debt=b.alloc_bits(1);b.bit_store(debt,False);b.cx(p,debt)
        # Keep the actual hook and its calls==1 assertion. Route only the
        # source-level prefix inverse3 through the hooked original function.
        saved=base.inverse3_inplace
        try:
            with nz.at_inverse([debt],False,False):
                if label!='original':base.inverse3_inplace=prior.inverse_three
                result=fn(b,x)
        finally:base.inverse3_inplace=saved
        assert b.num_allocated_qubits==6
        mask=km.array([m for t in result for m in t]);c=b.finish_circuit()
        xs=np.arange(128,dtype=np.uint16)&63;probe=np.array([np.arange(128)>=64],dtype=bool)
        bits=lambda a:np.array([(a>>i)&1 for i in range(6)],dtype=bool)
        total=0;z=0
        for seed in range(94000,94004):
            sim=km.Simulator(batch_size=128,seed=seed,counting_operations=True);sim.use_same_registers_as(c)
            sim.write_across_shots(x,bits(xs));sim.write_across_shots(p,probe);sim.do(c)
            assert np.array_equal(sim.read_across_shots(x),bits(np.array([v.inverse(int(a),6)for a in xs],dtype=np.uint16)))
            sr=[km.q(i)for i in range(6,c.num_qubits)]
            assert not sim.read_across_shots(km.array(sr)).any()
            debt_phase=np.logical_xor.reduce(sim.read_across_shots(mask)&bits(v.tower(6)[xs]),axis=0)
            want=debt_phase^(probe[0]&(xs==0));assert np.array_equal(sim.read_phase_flipped_across_shots(),want)
            total+=len(xs)
        c.to_file(str(out/(label+'.kmb')),format='kmb')
        rows[label]=dict(qubits=c.num_qubits,static=int(c.operation_statistics().num_toffoli_like),depth=c.reaction_depth(),shots=total,zero_errors=True,hook_assertion_passed=True)
    (out/'hook-review.json').write_text(json.dumps(rows,indent=2)+'\n');print(rows)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('harness','hook','adapter','out'):p.add_argument(x,type=Path)
    a=p.parse_args();run(a.harness.resolve(),a.hook.resolve(),a.adapter.resolve(),a.out.resolve())

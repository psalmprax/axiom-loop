"""Paired actual Kickmix simulation using official inverse-sqrt reference math.

Requires the authorized local official verifier and Kickmix package (Python 3.13).
Sampled pilot, explicitly not an official all-input/all-shot verification.
"""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
import kickmix as km
from invsqrt.verify_submission_invsqrt import ProblemSpecInvSqrt,reference_values,validate_registers,to_bits,from_bits,half_turns_to_units

def study(source,candidate,shots=1024):
    if type(shots) is not int or not 8<=shots<=16384:raise ValueError('pilot shot bound')
    spec=ProblemSpecInvSqrt.for_n_p(10);circuits=[km.Circuit.from_file(Path(p),format='kmx') for p in (source,candidate)];panels=[]
    for seed in (23019,901781):
        rng=np.random.default_rng(seed);xs=rng.integers(1,spec.max_x+1,shots,dtype=np.uint64);xs[:4]=[1,2,spec.max_x-1,spec.max_x]
        target,tol=reference_values(spec,xs);results=[];phases=[]
        for c in circuits:
            xreg,scratch=validate_registers(c,spec);sim=km.Simulator(batch_size=shots,seed=seed,counting_operations=True);start=time.perf_counter_ns()
            sim.clear_for_shot();sim.write_across_shots(xreg,to_bits(xs,spec.width));sim.do(c)
            restored=np.array_equal(from_bits(sim.read_across_shots(xreg)),xs);clean=not len(scratch) or not sim.read_across_shots(scratch).any()
            phase=np.array([half_turns_to_units(sim.read_shot_phase(i)) for i in range(shots)],dtype=np.uint64);diff=np.abs((phase-target).view(np.int64)).view(np.uint64);st=sim.operation_statistics()
            results.append(dict(qubits=c.num_qubits,input_restored=bool(restored),scratch_clean=bool(clean),phase_pass=bool(np.all(diff<=tol)),worst_error_ratio=float(np.max(diff/tol)),toffoli_like=int(st.num_toffoli_like),t_like=int(st.num_t_like),rotations=int(st.num_z_pow(min_clifford_hierarchy_level=4)),elapsed_ns=time.perf_counter_ns()-start));phases.append(phase)
        panel=dict(seed=seed,shots=shots,source=results[0],candidate=results[1],phase_equal=bool(np.array_equal(*phases)))
        if not panel['phase_equal'] or not all(r['input_restored'] and r['scratch_clean'] and r['phase_pass'] for r in results):raise RuntimeError('paired verification failed: '+json.dumps(panel))
        panels.append(panel)
    return dict(scope='sampled paired official-reference simulation, not full official verifier',source_sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(Path(candidate).read_bytes()).hexdigest(),panels=panels,full_official_verification=False,competition_promotion=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('candidate');p.add_argument('--shots',type=int,default=1024);a=p.parse_args();print(json.dumps(study(a.source,a.candidate,a.shots),sort_keys=True))

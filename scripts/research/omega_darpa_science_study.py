"""Reproduce the original generic software/synthetic patent-inspired comparisons."""
import argparse,json,platform
from pathlib import Path
import numpy,scipy
from apedp_dyn.omega_invariant_models import run as discovery,inverse_spectrum
from apedp_dyn.omega_quantum_accounting import run as quantum
from omega.omega_calibration_benchmark import run as metrology,energy_balance
from axiom_gtc.omega_scientific_kernels import actual_binary,block_sparse,stencil,algebraic_elimination
from scientia_x.omega_multiscale_search import run as multiscale
from scientia_x.omega_boolean_topology_benchmark import boolean_study,topology_study
from omega.omega_mutation_panels import run as panels
from scientia_x.omega_field_isotopy import discover
from axiom_gtc.omega_trace_projection import scalar_phase
from axiom_gtc.omega_dataflow_frames import compile_bilinear_phase,line_routing_upper_bound

def run(models):
    routing=[]
    for x in models:
        T=x["model"]["tensor"];c=discover(T);r,_=scalar_phase(c)
        routing.append(line_routing_upper_bound(compile_bilinear_phase(T,r),len(T)))
    route={k:sum(r[k] for r in routing) for k in routing[0]}
    return {"environment":{"python":platform.python_version(),"numpy":numpy.__version__,"scipy":scipy.__version__},
        "discovery":discovery(),"metrology":metrology(),"binary":actual_binary(models),"block_sparse":block_sparse(),
        "stencil":stencil(),"algebraic":algebraic_elimination(),"multiscale":multiscale(),"inverse_spectrum":inverse_spectrum(),
        "energy_balance":energy_balance(),"quantum_proxy":quantum(),"boolean":boolean_study(),"topology":topology_study(),"mutation_panels":panels(models),"routing_proxy":route}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("models",type=Path);a.add_argument("output",type=Path);p=a.parse_args()
    p.output.write_text(json.dumps(run(json.loads(p.models.read_text())),indent=2)+'\n')

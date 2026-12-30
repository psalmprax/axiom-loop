"""Combined regression; isolated algebraic tests, not native decoder verification."""
import json
import optimal_linear
import reversible_linear
import representation_equations as representation
import semilinear_equations as semilinear
import local_global_equations as local_global
import general_semilinear
import scalable_linear
import audit_scalable
import hecke_algebra
import source_operators
import reversible_field
import local_factors
import certified_schedule
import tower_circuit

def main():
    modules=(reversible_linear,optimal_linear,representation,semilinear,local_global,
             general_semilinear,scalable_linear,hecke_algebra,source_operators,reversible_field,
             local_factors,tower_circuit,certified_schedule)
    out={m.__name__:m.benchmark() for m in modules}
    out["audit_scalable"]=audit_scalable.audit()
    out["scope"]="Restricted algebraic experiments; not native decoder or quantum advantage"
    return out
if __name__=="__main__":
    print(json.dumps(main(),indent=2))

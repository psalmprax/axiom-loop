"""Reproducible combined regression entry point for the partial shtuka bridge."""
import json
import optimal_linear
import reversible_linear
import representation_equations as representation
import semilinear_equations as semilinear
import local_global_equations as local_global

def main():
    return {"scope":"restricted algebraic experiments; not native decoder or quantum advantage",
            "reversible_linear":reversible_linear.benchmark(),
            "optimal_linear":optimal_linear.benchmark(),
            "representation":representation.benchmark(),
            "semilinear":semilinear.benchmark(),
            "local_global":local_global.benchmark()}
if __name__=="__main__":
    print(json.dumps(main(),indent=2))

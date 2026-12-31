"""QOS exact shared-control compiler. Versioned candidate APIs."""
from .optimizer import optimize as optimize_v1, optimize_circuit as optimize_circuit_v1
from .optimizer_v2 import optimize as optimize_v2, optimize_circuit as optimize_circuit_v2
# Exact validated candidate interface; callers explicitly choose promotion.
optimize = optimize_v2
optimize_circuit = optimize_circuit_v2
__all__=['optimize','optimize_circuit','optimize_v1','optimize_circuit_v1','optimize_v2','optimize_circuit_v2']

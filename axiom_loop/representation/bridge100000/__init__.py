"""Experimental local proof-carrying contractions and exact radical amplitude field."""
from .local_trace import certify,verify_certificate,build_certificate,direct_oracle,greedy_order
from .radical_bridge import certify as certify_radical,verify as verify_radical,born
from .radical_trace import certify_trace as certify_radical_trace,verify_trace as verify_radical_trace
__all__=['certify','verify_certificate','build_certificate','direct_oracle','greedy_order','certify_radical','verify_radical','certify_radical_trace','verify_radical_trace','born']

# Optional SymPy dependency only for embedded lattice geometry.
def certify_embedded(data):
    from .embedded_certificate import certify as run
    return run(data)

def verify_embedded(data,certificate):
    from .embedded_certificate import verify as run
    return run(data,certificate)

__all__ += ['certify_embedded','verify_embedded']

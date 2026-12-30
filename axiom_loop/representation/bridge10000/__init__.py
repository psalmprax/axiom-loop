"""Experimental ordered matrix and bounded CRT exact representation adapters."""
from .ordered_bridge import certify as certify_ordered,verify as verify_ordered,optimize as optimize_ordered,basis_transport as transport_ordered_basis
from .modular_bridge import certify as certify_crt,verify as verify_crt
__all__=['certify_ordered','verify_ordered','optimize_ordered','transport_ordered_basis','certify_crt','verify_crt']

# Lazy imports preserve the standard-library-only scalar/operator path.
def certify_atlas(data):
    from .atlas_adapter import certify_atlas as run
    return run(data)

def verify_atlas(data,certificate):
    from .atlas_adapter import verify_atlas as run
    return run(data,certificate)

__all__ += ['certify_atlas','verify_atlas']

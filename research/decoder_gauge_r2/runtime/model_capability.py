"""Fail-closed capability comparison; compares semantics, not just bit width."""
from dataclasses import dataclass,asdict

@dataclass(frozen=True)
class Capability:
    version: str
    domain: str
    cardinality: int
    characteristic: int
    representation: str
    primitive: str
    effects: str

MODEL=Capability("v1","Z/8Z",8,8,"learned-stochastic-float64","primitive-recoder","nonunitary-probability")
GF4096=Capability("v1","GF(2^12;0x1053)",4096,2,"signed-reversible-bits","field-multiply-inverse","coherent-unitary")
R1_BANK=Capability("v1","GF(2^12;0x1053)",4096,2,"signed-reversible-bits","root-membership-phase","measurement-feedback")

def dispatch_capability(required,offered):
    fields=list(asdict(required))
    mismatch=[f for f in fields if getattr(required,f)!=getattr(offered,f)]
    # Matching capability is necessary, never sufficient for candidate admission.
    return {"candidate_admitted":False,
            "mode":"incumbent-only","mismatches":mismatch,
            "reason":"different operation semantics" if mismatch else "missing independent implementation equivalence receipt"}

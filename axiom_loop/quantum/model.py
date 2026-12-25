"""Immutable circuit contract shared by the independent discovery engines."""
from dataclasses import dataclass
import hashlib,json

ARITY={'X':1,'CX':2,'CCX':3,'SWAP':2,'Z':1,'CZ':2,'CCZ':3,'NEG':0}

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def digest(obj):return hashlib.sha256(canonical(obj)).hexdigest()

@dataclass(frozen=True)
class Circuit:
    wires:tuple
    clean:tuple
    gates:tuple
    def __post_init__(self):
        if type(self.wires) is not tuple or not self.wires or any(type(w) is not int or w<0 for w in self.wires) or tuple(sorted(set(self.wires)))!=self.wires:
            raise ValueError("unique sorted nonnegative wire labels")
        if type(self.clean) is not tuple or tuple(sorted(set(self.clean)))!=self.clean or not set(self.clean)<=set(self.wires):
            raise ValueError("invalid clean contract")
        if type(self.gates) is not tuple:raise ValueError("immutable gates required")
        for g in self.gates:
            if type(g) is not tuple or not g or g[0] not in ARITY or len(g)!=ARITY[g[0]]+1 or any(type(w) is not int for w in g[1:]) or len(set(g[1:]))!=len(g[1:]) or not set(g[1:])<=set(self.wires):
                raise ValueError(f"invalid gate {g}")
    @property
    def logical(self):return tuple(w for w in self.wires if w not in self.clean)
    def data(self):return dict(wires=self.wires,clean=self.clean,gates=self.gates)
    @property
    def id(self):return digest(self.data())
    @classmethod
    def from_data(cls,x):return cls(tuple(x['wires']),tuple(x['clean']),tuple(tuple(g) for g in x['gates']))

def resources(c):
    # Dependency depth for the declared circuit, not hardware reaction depth.
    levels={q:0 for q in c.wires};depth=0
    for op,*q in c.gates:
        d=1+max((levels[w] for w in q),default=0)
        for w in q:levels[w]=d
        depth=max(depth,d)
    t=sum(g[0] in ('CCX','CCZ') for g in c.gates)
    q=len(c.wires)
    return dict(qubits=q,toffoli=t,dependency_depth=depth,gates=len(c.gates),cost=q*q*t)

def objective(c):
    r=resources(c);return tuple(r[x] for x in ('cost','qubits','toffoli','dependency_depth','gates'))

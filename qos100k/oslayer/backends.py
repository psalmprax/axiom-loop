"""Trusted registry and exact basis-state reversible reference backend."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib,inspect,json,pathlib
from .ir import parse,digest,canonical,validate_json_result,is_sha

@dataclass(frozen=True)
class Registered:
    name:str
    identity:str
    backend:object

class Registry:
    """Only local trusted construction can register Python backend objects."""
    def __init__(self):self._entries={}
    def register(self,b):
        name=b.name
        if type(name)is not str or not name or len(name)>80 or name in self._entries:raise ValueError("duplicate or invalid backend")
        for f in ("validate","execute","verify","estimate"):
            if not callable(getattr(b,f,None)):raise ValueError("backend missing "+f)
        # Bind implementation module bytes and declared dependency identities.
        # This is reproducibility identity, not cryptographic code provenance.
        identity=self._identity(b)
        self._entries[name]=Registered(name,identity,b)
    @staticmethod
    def _identity(b):
        path=pathlib.Path(inspect.getfile(type(b)))
        dep=getattr(b,"dependency_identity","none")
        if type(dep)is not str:raise ValueError("backend dependency identity must be text")
        return digest({"name":b.name,"module_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                       "ir_sha256":hashlib.sha256(pathlib.Path(__file__).with_name("ir.py").read_bytes()).hexdigest(),
                       "dependency_identity":dep})
    def get(self,name):
        if name not in self._entries:raise ValueError("unknown backend")
        r=self._entries[name]
        if self._identity(r.backend)!=r.identity:raise ValueError("registered backend identity drift")
        return r
    def list(self):return [{"name":r.name,"identity":r.identity}for r in self._entries.values()]

class BasisBackend:
    """Exact reversible classical basis-state subset, not a universal simulator.

    X/CX/CCX permutations and Z/CZ/CCZ signed phases only. Since no
    superpositions are admitted, every measurement is a deterministic bit.
    """
    name="basis-exact-v1"
    dependency_identity="stdlib-python"
    ops={"X","CX","CCX","Z","CZ","CCZ","SWAP","M"}
    def _parse(self,circuit):
        c=parse(circuit)
        if any(g[0]not in self.ops for g in c.gates):raise ValueError("basis backend cannot admit superposition gates")
        return c
    def validate(self,circuit):self._parse(circuit)
    def estimate(self,circuit,shots):
        c=parse(circuit)
        # Bound Python's integer representation conservatively and include IR
        # wire/gate records and output digest streaming. Logical estimate only.
        return {"memory_bytes":max(1,256*(len(c.gates)+c.measurements)+8*c.qubits),
                "work_units":max(1,len(c.gates)+c.measurements+c.measurements*shots)}
    def execute(self,circuit,shots,seed):
        c=self._parse(circuit);v=bytearray(c.qubits);phase=0;measured=[]
        for op,*w in c.gates:
            if op in ("X","CX","CCX"):
                if all(v[q] for q in w[:-1]):v[w[-1]]^=1
            elif op=="SWAP":
                v[w[0]],v[w[1]]=v[w[1]],v[w[0]]
            elif op=="M":measured.append(v[w[0]])
            elif all(v[q] for q in w):phase^=1
        measured.extend(v[q] for q in c.measure)
        bitrow=bytes(48+b for b in measured)
        h=hashlib.sha256()
        for _ in range(shots):h.update(bitrow)
        out={"shots":shots,"measurement_bits":c.measurements,"measurement_sha256":h.hexdigest(),
             "measurement_encoding":"shot-major ascii bits, no delimiter",
             "first_measurement":bitrow.decode() if len(bitrow)<=4096 else None,
             "metrics":{"static_toffoli_like":c.toffoli_like,"logical_shot_toffoli_like":c.toffoli_like*shots,
                        "basis_phase_parity":phase,"scope":"computational-basis reversible only"}}
        if len(bitrow)<=1024:out["counts"]={bitrow.decode():shots}
        return out
    def verify(self,circuit,shots,seed,result):
        # Independent set-based action, not bytearray state or execute().
        c=parse(circuit);occupied=set();out=[];phase=False
        for g in c.gates:
            op,*w=g
            if op in ("X","CX","CCX"):
                if set(w[:-1])<=occupied:occupied.symmetric_difference_update({w[-1]})
            elif op=="SWAP":
                if (w[0]in occupied)!=(w[1]in occupied):occupied.symmetric_difference_update(set(w))
            elif op=="M":out.append(str(int(w[0]in occupied)))
            elif set(w)<=occupied:phase=not phase
        out.extend(str(int(q in occupied))for q in c.measure);word="".join(out)
        h=hashlib.sha256()
        for _ in range(shots):h.update(word.encode("ascii"))
        expected={"shots":shots,"measurement_bits":c.measurements,"measurement_sha256":h.hexdigest(),
                  "measurement_encoding":"shot-major ascii bits, no delimiter",
                  "first_measurement":word if len(word)<=4096 else None,
                  "metrics":{"static_toffoli_like":c.toffoli_like,"logical_shot_toffoli_like":c.toffoli_like*shots,
                             "basis_phase_parity":int(phase),"scope":"computational-basis reversible only"}}
        if len(word)<=1024:expected["counts"]={word:shots}
        return {"passed":result==expected,"independent":True,
                "scope":"independent set-state exact value and signed phase verification on computational-basis circuit"}

def default_registry():
    r=Registry();r.register(BasisBackend())
    # Optional backend import is explicit. No arbitrary plugin path from IR.
    try:
        from ..stabilizer.stabilizer_backend import Backend
    except ImportError:
        pass
    else:r.register(Backend())
    try:
        from ..tensor.backend import ExactMPSBackend
    except ImportError:
        pass
    else:r.register(ExactMPSBackend(max_bond=4))
    return r

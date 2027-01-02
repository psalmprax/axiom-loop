"""Exact coherent amplitudes of bounded Clifford+T circuits on a classical CPU."""
from field import *
from dataclasses import dataclass
from functools import lru_cache

@dataclass(frozen=True)
class Circuit:
    qubits:int
    gates:tuple
    start:int=0
    final:int=0
    plus_mask:int=0
    def __post_init__(self):
        if type(self.qubits) is not int or not 1<=self.qubits<=8 or not self.gates:raise ValueError("scope")
        if not 0<=self.start<1<<self.qubits or not 0<=self.final<1<<self.qubits or type(self.plus_mask) is not int or not 0<=self.plus_mask<1<<self.qubits:raise ValueError("basis")
        for g in self.gates:
            if len(g) not in (2,3) or g[0] not in ("H","T","TD","S","SD","X","Z","CX","CZ") or any(type(q) is not int or not 0<=q<self.qubits for q in g[1:]) or (g[0] in ("CX","CZ"))!=(len(g)==3) or len(set(g[1:]))!=len(g[1:]):raise ValueError("gate")
    def initial(self):
        scale=ONE
        for _ in range(self.plus_mask.bit_count()):scale*=R
        return tuple(((-scale if ((i&self.start&self.plus_mask).bit_count()&1) else scale) if (i&~self.plus_mask)==(self.start&~self.plus_mask) else ZERO) for i in range(1<<self.qubits))
    def advance(self,v,a):
        g=self.gates[a];name,q=g[:2];bit=1<<q
        if name=="H":
            out=[ZERO]*len(v)
            for j in range(len(v)):
                if not j&bit:
                    out[j]=(v[j]+v[j|bit])*R;out[j|bit]=(v[j]-v[j|bit])*R
            return tuple(out)
        if name=="X":return tuple(v[j^bit] for j in range(len(v)))
        if name=="CX":
            t=1<<g[2];return tuple(v[j^t] if j&bit else v[j] for j in range(len(v)))
        if name=="CZ":
            t=1<<g[2];return tuple(-v[j] if j&bit and j&t else v[j] for j in range(len(v)))
        phase={"T":T,"TD":T.conj(),"S":I,"SD":-I,"Z":-ONE}[name]
        return tuple(v[j]*phase if j&bit else v[j] for j in range(len(v)))
    def observe(self,w):return self.state(w)[self.final]
    @lru_cache(maxsize=20000)
    def state(self,w):
        if not w:return self.initial()
        return self.advance(self.state(w[:-1]),w[-1])

"""Independent scalar circuit evaluator, exact bounded equivalence and falsification."""
from dataclasses import dataclass,asdict
import random
from .model import Circuit,resources

@dataclass(frozen=True)
class Certificate:
    reference:str
    candidate:str
    status:str
    assignments:int
    counterexample:dict|None
    resources:dict
    def data(self):return asdict(self)

def evaluate(c, assignment):
    if not 0<=assignment<1<<len(c.logical):raise ValueError("assignment outside input domain")
    # Independent representation: bitwise integer simulation, not ANF.
    pos={w:i for i,w in enumerate(c.wires)}
    x=sum(((assignment>>i)&1)<<pos[w] for i,w in enumerate(c.logical));phase=0
    for op,*qs in c.gates:
        q=[pos[w] for w in qs]
        if op=='X':x^=1<<q[0]
        elif op=='CX':
            if x>>q[0]&1:x^=1<<q[1]
        elif op=='CCX':
            if x>>q[0]&1 and x>>q[1]&1:x^=1<<q[2]
        elif op=='SWAP':
            if (x>>q[0]^x>>q[1])&1:x^=(1<<q[0])|(1<<q[1])
        elif op in ('Z','CZ','CCZ'):
            if all(x>>w&1 for w in q):phase^=1
        elif op=='NEG':phase^=1
        else:raise ValueError(op)
    return tuple((w,(x>>pos[w])&1) for w in c.logical),tuple((w,(x>>pos[w])&1) for w in c.clean),phase

def certify(ref,cand,*,max_inputs=12,seed=0,probes=16):
    if ref.logical!=cand.logical or not set(cand.clean)<=set(ref.clean):
        return Certificate(ref.id,cand.id,'REJECT_CONTRACT',0,None,resources(cand))
    n=len(ref.logical);N=1<<n;rng=random.Random(seed)
    probe=tuple(dict.fromkeys([0,N-1,*[rng.randrange(N) for _ in range(min(probes,N))]]))
    seen=set(probe)
    seq=probe if n>max_inputs else (*probe,*(i for i in range(N) if i not in seen))
    checked=0
    for i in seq:
        a,aj,p=evaluate(ref,i);b,bj,q=evaluate(cand,i);checked+=1
        if a!=b or any(x for _,x in aj) or any(x for _,x in bj) or p!=q:
            return Certificate(ref.id,cand.id,'REJECT_COUNTEREXAMPLE',checked,dict(input=i,reference=[a,aj,p],candidate=[b,bj,q]),resources(cand))
    return Certificate(ref.id,cand.id,'EXACT' if n<=max_inputs else 'SAMPLED_ONLY',checked,None,resources(cand))

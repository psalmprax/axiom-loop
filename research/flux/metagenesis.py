"""AXIOM-METAGENESIS: defeasible finite models, bounded context certificates.

Standard observation-table refinement, not a new branch of math. No oracle
access to hidden state, ground truth, model size, or future data. A certificate
states the exact tested horizon; it does not claim unbounded equivalence.
"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import product
from math import log, sqrt
from typing import Callable, Hashable
from genesis import infer, laws

Word = tuple[int, ...]
class EvidenceLimit(Exception): pass
class DomainViolation(Exception): pass

class ExactAccess:
    def __init__(self, observe: Callable[[Word], Hashable], limit: int):
        if limit < 1:
            raise ValueError("positive query budget required")
        self.observe, self.limit = observe, limit
        self.cache: dict[Word, Hashable] = {}
        self.reads = self.preparations = self.symbol_steps = 0

    def __call__(self, word: Word):
        if word not in self.cache:
            if len(self.cache) >= self.limit:
                raise EvidenceLimit("distinct observation budget exhausted")
            v = self.observe(word)
            hash(v)
            self.cache[word] = v
            self.reads += 1
            self.preparations += 1
            self.symbol_steps += len(word)
        return self.cache[word]

class ShotAccess(ExactAccess):
    """Fixed sequential checkpoints, union-bound control over adaptive queries.

    Each oracle call is one independent Bernoulli preparation/measurement.
    Assumption: probability for latent bit 0 is <1/2, for bit 1 >1/2. If the
    majority cannot be certified, refuse. Bound is conditional on this
    observation model; correlated or biased readout can invalidate it.
    """
    def __init__(self, observe, limit, alpha=.05, checkpoints=(16,32,64,128)):
        super().__init__(observe,limit)
        if not (0 < alpha < 1) or not checkpoints or tuple(sorted(set(checkpoints))) != checkpoints or min(checkpoints)<1:
            raise ValueError("invalid statistical budget")
        self.alpha, self.checkpoints = alpha, checkpoints
        self.trials: dict[Word, tuple[int,int,float]] = {}
        self.unresolved: set[Word] = set()

    def __call__(self, word):
        if word in self.cache: return self.cache[word]
        if word in self.unresolved: raise EvidenceLimit("previously unresolved noisy observation")
        if len(self.cache)+len(self.unresolved)>=self.limit:
            raise EvidenceLimit("distinct observation budget exhausted")
        n=ones=0
        for goal in self.checkpoints:
            while n<goal:
                y=self.observe(word)
                if y not in (0,1): raise ValueError("Bernoulli observation required")
                n+=1;ones+=int(y);self.preparations+=1;self.symbol_steps+=len(word)
            radius=sqrt(log(2*self.limit*len(self.checkpoints)/self.alpha)/(2*n))
            self.trials[word]=(n,ones,radius)
            if ones/n-radius>.5 or ones/n+radius<.5:
                self.cache[word]=int(ones/n>.5);self.reads+=1;return self.cache[word]
        self.unresolved.add(word)
        raise EvidenceLimit("ambiguous noisy observation at maximum shots")

@dataclass(frozen=True)
class Moore:
    alphabet: tuple[int,...]
    outputs: tuple[Hashable,...]
    transitions: tuple[tuple[int,...],...]
    start: int=0
    def predict(self, word: Word):
        state=self.start
        for a in word:state=self.transitions[state][self.alphabet.index(a)]
        return self.outputs[state]

@dataclass(frozen=True)
class ContextCertificate:
    status: str
    horizon: int
    model: Moore | None
    prefixes: tuple[Word,...]
    suffixes: tuple[Word,...]
    counterexamples: tuple[Word,...]
    reads: int
    preparations: int
    symbol_steps: int
    reason: str | None

def words(alpha,horizon):
    for n in range(horizon+1): yield from product(alpha,repeat=n)

def infer_context(access: ExactAccess, alphabet: tuple[int,...], target_horizon: int,
                  state_cap: int=32):
    """Counterexample-guided observation table with exact bounded validation.

    Membership access only. Closing the table is a hypothesis, never a proof.
    After each hypothesis, enumerate the requested finite language in increasing
    length; use the first distinguishing word to refine the context. Revalidate
    every earlier word after changing a hypothesis (cached observations are fine).
    On budget exhaustion, the most recent validated prefix remains explicitly
    bounded. For ShotAccess a certified observation is statistical, not exact.
    """
    if not alphabet or len(set(alphabet))!=len(alphabet) or target_horizon<0 or state_cap<1:
        raise ValueError("invalid alphabet or bounds")
    S=[()];E=[()];counter=[];model=None;cert=-1
    def row(w):return tuple(access(w+e) for e in E)
    def finish(status,reason=None):
        return ContextCertificate(status,cert,model,tuple(S),tuple(E),tuple(counter),access.reads,
                                  access.preparations,access.symbol_steps,reason)
    try:
        while True:
            while True:
                rows={p:row(p) for p in S}
                if len(set(rows.values()))>state_cap:
                    raise EvidenceLimit("representation state cap exceeded")
                distinct=set(rows.values())
                missing=next((p+(a,) for p in S for a in alphabet if row(p+(a,)) not in distinct),None)
                if missing is not None:
                    S.append(missing);continue
                suffix=None
                for i,p in enumerate(S):
                    for q in S[i+1:]:
                        if rows[p]!=rows[q]:continue
                        for a in alphabet:
                            rp,rq=row(p+(a,)),row(q+(a,))
                            if rp!=rq:
                                suffix=(a,)+E[next(j for j,(x,y) in enumerate(zip(rp,rq)) if x!=y)]
                                break
                        if suffix is not None:break
                    if suffix is not None:break
                if suffix is not None:
                    if suffix in E:raise AssertionError("consistency failed without distinguishing suffix")
                    E.append(suffix);continue
                break
            reps={}
            for p in S:reps.setdefault(row(p),p)
            row_list=list(reps);ix={r:i for i,r in enumerate(row_list)}
            model=Moore(alphabet,tuple(r[0] for r in row_list),
                        tuple(tuple(ix[row(p+(a,))] for a in alphabet) for p in reps.values()),ix[row(())])
            cert=-1
            witness=None
            for n in range(target_horizon+1):
                for w in product(alphabet,repeat=n):
                    if model.predict(w)!=access(w):
                        witness=w;break
                if witness is not None:break
                cert=n
            if witness is None:
                return finish("STATISTICAL_HORIZON" if isinstance(access,ShotAccess) else "EXACT_HORIZON")
            counter.append(witness)
            expanded=False
            for i in range(len(witness)+1):
                p=witness[:i]
                if p not in S:S.append(p);expanded=True
            if not expanded:raise AssertionError("counterexample failed to refine prefixes")
    except EvidenceLimit as e:
        return finish("ABSTAIN",str(e))

def audit_operation(observe: Callable[[int,int],int], budget: int=16):
    """R9 candidate is defeasible. Measure every cell before unconditional claim.

    If candidate hypotheses are contradicted, retain the contradiction and
    collect remaining entries. A partial table is never promoted to an exact law.
    """
    if not 1<=budget<=16:raise ValueError("operation budget 1..16")
    observed={}
    candidate=None;contradictions=[]
    def query(a,b):
        i=4*a+b
        if i not in observed:
            if len(observed)>=budget:raise EvidenceLimit("operation budget exhausted")
            v=observe(a,b)
            if type(v) is not int or v not in range(4):raise DomainViolation("closure violation: expected integer symbol 0..3")
            observed[i]=v
        return observed[i]
    try:
        candidate,_=infer(query)
    except DomainViolation as e:
        return {"status":"ABSTAIN","reads":len(observed)+1,"table":None,"contradictions":[str(e)]}
    except ValueError:
        # Associativity contradiction. No assertion of a model.
        contradictions.append("candidate family inconsistent")
    except EvidenceLimit:
        return {"status":"ABSTAIN","reads":len(observed),"table":None,"contradictions":contradictions}
    # Independent validation, deterministic order determined without truth.
    for i in range(16):
        if i in observed:continue
        try:v=query(*divmod(i,4))
        except EvidenceLimit:break
        except DomainViolation as e:
            return {"status":"ABSTAIN","reads":len(observed)+1,"table":None,"contradictions":contradictions+[str(e)]}
        if candidate is not None and candidate[i]!=v:contradictions.append((i,candidate[i],v))
    if len(observed)!=16:
        return {"status":"ABSTAIN","reads":len(observed),"table":None,"contradictions":contradictions}
    table=tuple(observed[i] for i in range(16))
    associative=all(table[4*table[4*a+b]+c]==table[4*a+table[4*b+c]] for a,b,c in product(range(4),repeat=3))
    return {"status":"EXACT_TABLE","reads":16,"table":table,"associative":associative,
            "contradictions":contradictions}

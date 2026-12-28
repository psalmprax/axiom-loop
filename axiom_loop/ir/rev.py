"""Bounded clean reversible pebble IR with a strict emission/lifetime contract.

Inputs are immutable. DAG nodes are XOR or AND of two distinct earlier values.
Each node toggle computes into zero scratch or releases it by uncomputation; the
same dependencies must be live. Output effects occur exactly once, by CX into
arbitrary targets. No measurement, dirty wires or implicit erasure are supported.
"""
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from axiom_loop.quantum.model import Circuit, resources


@dataclass(frozen=True)
class Node:
    op: str
    lhs: int
    rhs: int


@dataclass(frozen=True)
class Program:
    inputs: int
    nodes: tuple[Node, ...]
    outputs: tuple[int, ...]

    def __post_init__(self):
        if type(self.inputs) is not int or self.inputs < 2 or type(self.nodes) is not tuple or type(self.outputs) is not tuple or not self.outputs:
            raise ValueError('invalid program')
        for i,n in enumerate(self.nodes):
            if not isinstance(n,Node) or n.op not in ('xor','and') or n.lhs == n.rhs or any(type(k) is not int or not 0 <= k < self.inputs+i for k in (n.lhs,n.rhs)):
                raise ValueError('invalid DAG node')
        if any(type(x) is not int or not 0 <= x < self.inputs+len(self.nodes) for x in self.outputs):
            raise ValueError('invalid output')


def search(program, budget, *, max_states=250_000, and_weight=1):
    """Exact shortest clean compute/copy/uncompute path at fixed scratch cap.

    Returns OPTIMAL, INFEASIBLE, or UNKNOWN_LIMIT; truncation is never infeasible.
    Integer cost weights AND toggles, all actual gates otherwise unit weighted.
    """
    if type(budget) is not int or budget < 0 or type(and_weight) is not int or and_weight < 1 or type(max_states) is not int or max_states < 1:
        raise ValueError('invalid search bound')
    P = program
    if len(P.nodes) > 18 or len(P.outputs) > 12:
        raise ValueError('bounded search domain exceeded')
    allout = (1 << len(P.outputs))-1
    live0, done0 = 0,0
    start=(live0, done0); goal=(0,allout)
    dist={start:0}; prev={}; tie=count(); queue=[(0,next(tie),start)]; expanded=0
    def have(live,i):
        return i < P.inputs or bool(live & (1 << (i-P.inputs)))
    while queue:
        cost, _, state = heappop(queue)
        if dist[state] != cost:
            continue
        if state==goal:
            path=[]
            while state!=start:
                state, act = prev[state]; path.append(act)
            return {'status':'OPTIMAL','cost':cost,'actions':tuple(reversed(path)),'expanded':expanded,'budget':budget}
        if expanded >= max_states:
            return {'status':'UNKNOWN_LIMIT','expanded':expanded,'budget':budget}
        expanded += 1
        live, done=state
        possibilities=[]
        for j,n in enumerate(P.nodes):
            bit=1<<j
            if have(live,n.lhs) and have(live,n.rhs) and (live&bit or live.bit_count()<budget):
                possibilities.append(((live ^ bit, done), ('toggle',j), and_weight if n.op=='and' else 2))
        for k,v in enumerate(P.outputs):
            if not done & (1<<k) and have(live,v):
                possibilities.append(((live,done | (1<<k)), ('copy',k),1))
        for nextstate,action,price in possibilities:
            new=cost+price
            if new<dist.get(nextstate,float('inf')):
                dist[nextstate]=new; prev[nextstate]=(state,action); heappush(queue,(new,next(tie),nextstate))
    return {'status':'INFEASIBLE','expanded':expanded,'budget':budget}


def emit(program, actions, budget):
    """Fail-closed allocator emitting only exact self-inverse gates and clean reuse."""
    if type(budget) is not int or budget<0: raise ValueError("bad scratch cap")
    P=program; logical=P.inputs+len(P.outputs); slots={}; free=set(range(logical,logical+budget)); gates=[]; done=set(); peak=0
    def wire(i):
        if i<P.inputs: return i
        if i-P.inputs not in slots: raise ValueError('dead dependency')
        return slots[i-P.inputs]
    for op,k in actions:
        if op=='toggle' and type(k) is int and 0<=k<len(P.nodes):
            node=P.nodes[k]; a,b=wire(node.lhs),wire(node.rhs)
            removing=k in slots
            if removing: target=slots[k]
            else:
                if not free: raise ValueError('scratch cap exceeded')
                target=min(free); free.remove(target); slots[k]=target; peak=max(peak,len(slots))
            gates.extend([('CCX',a,b,target)] if node.op=='and' else [('CX',a,target),('CX',b,target)])
            if removing: del slots[k]; free.add(target)
        elif op=='copy' and type(k) is int and 0<=k<len(P.outputs) and k not in done:
            gates.append(('CX',wire(P.outputs[k]),P.inputs+k)); done.add(k)
        else: raise ValueError('illegal REV action')
    if slots or len(done)!=len(P.outputs): raise ValueError('unrestored scratch or missing effect')
    # Only emit actually used slots, including possible gaps (lowest-free allocation).
    return Circuit(tuple(range(logical+peak)),tuple(range(logical,logical+peak)),tuple(gates))


def verify_program(program,circuit,*,max_inputs=12):
    """Independent exhaustive semantic oracle; no reuse of planner/emitter logic."""
    from axiom_loop.quantum.verify import evaluate
    logical=program.inputs+len(program.outputs)
    if logical>max_inputs: raise ValueError('exhaustive bound exceeded')
    if circuit.logical!=tuple(range(logical)): raise ValueError('layout mismatch')
    for p in range(1<<logical):
        vals=[(p>>i)&1 for i in range(program.inputs)]
        for n in program.nodes:
            a,b=vals[n.lhs],vals[n.rhs]; vals.append(a^b if n.op=='xor' else a&b)
        want=p
        for i,k in enumerate(program.outputs): want ^= vals[k]<<(program.inputs+i)
        got,clean,phase=evaluate(circuit,p)
        if sum(v<<w for w,v in got)!=want or any(v for _,v in clean) or phase:
            raise ValueError(f'counterexample {p}')
    return {'status':'EXACT_EXHAUSTIVE','assignments':1<<logical,'resources':resources(circuit)}


def checkpoint_chain(program, budget, *, max_actions=250000):
    """Balanced reversible pebbling for a single chain of arbitrary length.

    Each noninitial node must depend on its predecessor and one immutable
    input. A bridge toggles only its endpoint, restoring all internal nodes.
    A budget miss is inconclusive about other schedules.
    """
    if any(type(x) is not int or x<0 for x in (budget,max_actions)):
        raise ValueError("invalid limits")
    n = len(program.nodes)
    if not n or program.outputs != (program.inputs+n-1,):
        raise ValueError("require the final chain value as the only output")
    for j, node in enumerate(program.nodes[1:], 1):
        if sorted(w for w in (node.lhs,node.rhs) if w>=program.inputs) != [program.inputs+j-1]:
            raise ValueError("non-chain dependency")
    actions = []
    live = set()
    peak = 0

    def bridge(lo, hi):
        nonlocal peak
        if hi-lo == 1:
            if len(actions) >= max_actions//2:
                raise OverflowError
            q = hi-1
            actions.append(("toggle",q))
            live.symmetric_difference_update([q])
            peak = max(peak,len(live))
            if peak>budget:
                raise OverflowError
            return
        mid = (lo+hi)//2
        bridge(lo,mid)
        bridge(mid,hi)
        bridge(lo,mid)

    try:
        bridge(0,n)
    except OverflowError:
        return {"status":"UNKNOWN_LIMIT"}
    if live!={n-1} or 2*len(actions)+1>max_actions:
        return {"status":"UNKNOWN_LIMIT"}
    seq = tuple(actions+[("copy",0)]+actions[::-1])
    circuit = emit(program,seq,peak)
    return dict(status="FEASIBLE_CHAIN",actions=seq,peak=peak,
                resources=resources(circuit))

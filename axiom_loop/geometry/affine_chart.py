"""Rebase exact nonlinear coordinates; carry affine control frames across gates.

Each gate gives g_i = (a_i & b_i) XOR shift_i. A triangular coordinate
change g_i -> g_i XOR affine(previous) preserves the entire output map;
the compiler pays the shift and its cleanup, and restores scratch exactly.
"""
from dataclasses import dataclass
import random

@dataclass(frozen=True)
class Chart:
    n: int
    gates: tuple
    outputs: tuple

    @classmethod
    def from_certificate(cls, cert):
        return cls(cert.input_bits, tuple((a,b,0) for a,b in cert.gates), cert.outputs)

def rebase(chart, i, mask):
    if not 0 <= i < len(chart.gates):raise ValueError("gate index")
    bit=1 << (chart.n+1+i)
    if not 0 <= mask < bit:
        raise ValueError("noncausal chart shift")
    def sub(v): return v ^ mask if v & bit else v
    gates=list(chart.gates)
    a,b,s=gates[i]
    gates[i]=(a,b,s^mask)
    gates[i+1:]=[tuple(sub(v) for v in g) for g in gates[i+1:]]
    return Chart(chart.n,tuple(gates),tuple(sub(v) for v in chart.outputs))

def orient(gates):
    """Minimum transitions between two interchangeable parity accumulators."""
    states={(0,0):(0,())}
    for a,b,_ in gates:
        nxt={}
        for pair in ((a,b),(b,a)):
            nxt[pair]=min((cost+(pair[0]^old[0]).bit_count()+(pair[1]^old[1]).bit_count(),
                           path+(pair,)) for old,(cost,path) in states.items())
        states=nxt
    return min(states.values())

def cost(chart):
    changes,_=orient(chart.gates)
    return 2*changes+2*sum(s.bit_count() for a,b,s in chart.gates)+sum(o.bit_count() for o in chart.outputs)

def optimize(chart, seed=83021, sweeps=8, random_masks=32):
    rng=random.Random(seed); current=chart; initial=cost(chart);history=[];probes=0
    for sweep in range(sweeps):
        before=cost(current)
        order=list(range(len(current.gates)));rng.shuffle(order)
        for i in order:
            n=current.n+1+i
            masks={1<<j for j in range(n)}
            masks.update((1<<j)|(1<<k) for j in range(n) for k in range(j))
            masks.update(rng.randrange(1,1<<n) for _ in range(random_masks))
            best=current; bestcost=cost(best)
            for m in sorted(masks):
                candidate=rebase(current,i,m); value=cost(candidate);probes+=1
                if value<bestcost:best,bestcost=candidate,value
            current=best
        after=cost(current);history.append((before,after))
        if after==before:break
    return current,dict(initial=initial,final=cost(current),sweeps=history,proposals=probes)

def compile_chart(chart, measurement_cleanup=False):
    n=chart.n; no=len(chart.outputs); ng=len(chart.gates)
    if not ng: raise ValueError("empty chart")
    wires=[None]+list(range(n))+list(range(n+no,n+no+ng))
    s0=n+no+ng;s1=s0+1
    lines=[f"APPEND_TO_REGISTER q{i} r0" for i in range(n)]+["REGISTER r0"]
    lines += [f"APPEND_TO_REGISTER q{n+j} r1" for j in range(no)]+["REGISTER r1"]
    def terms(mask,t):
        if not 0<=mask<1<<len(wires):raise ValueError("mask range")
        if mask&1:lines.append(f"X q{t}")
        for i in range(1,len(wires)):
            if mask>>i&1:lines.append(f"CX q{wires[i]} q{t}")
    def change(old,new):
        terms(old[0]^new[0],s0);terms(old[1]^new[1],s1)
    _,path=orient(chart.gates);prev=(0,0)
    for i,((a,b,s),pair) in enumerate(zip(chart.gates,path)):
        if any(not 0<=v<1<<(n+1+i) for v in (a,b,s)):raise ValueError("noncausal chart")
        change(prev,pair);prev=pair;t=wires[n+1+i]
        lines.append(f"CCX q{s0} q{s1} q{t}");terms(s,t)
    for j,o in enumerate(chart.outputs):terms(o,n+j)
    for i in reversed(range(ng)):
        pair=path[i];change(prev,pair);prev=pair;t=wires[n+1+i]
        terms(chart.gates[i][2],t)
        if measurement_cleanup:
            lines += [f"HMR q{t} b{i}",f"CZ q{s0} q{s1} if b{i}"]
        else:lines.append(f"CCX q{s0} q{s1} q{t}")
    change(prev,(0,0))
    return "\n".join(lines)+"\n",dict(total_qubits=n+no+ng+2,toffoli_like=ng if measurement_cleanup else 2*ng,measurement_bits=ng if measurement_cleanup else 0)

def compile_eager(chart, measurement_cleanup=False):
    """Emit output coordinates immediately, reclaim dead leaf products.

    Every cleanup uses the same predecessor values as forward computation.
    No recomputation, dirty-output assumptions, or uncharged parity storage.
    """
    n=chart.n;no=len(chart.outputs);ng=len(chart.gates)
    if not ng:raise ValueError("empty chart")
    # Use counts include not-yet-computed dependents and already-live
    # dependents whose eventual cleanup still requires the predecessor.
    parents=[]
    for i,gate in enumerate(chart.gates):
        if any(not 0<=m<1<<(n+1+i) for m in gate):raise ValueError("noncausal chart")
        m=gate[0]|gate[1]|gate[2]
        parents.append([j for j in range(i) if m>>(n+1+j)&1])
    uses=[0]*ng
    for p in parents:
        for j in p:uses[j]+=1
    actions=[];live=set();peak=0
    for i in range(ng):
        actions.append(('compute',i));live.add(i);peak=max(peak,len(live))
        while True:
            dead=[j for j in live if uses[j]==0]
            if not dead:break
            j=max(dead);actions.append(('clean',j));live.remove(j)
            for k in parents[j]:uses[k]-=1
    assert not live and not any(uses)
    lines=[f"APPEND_TO_REGISTER q{i} r0" for i in range(n)]+["REGISTER r0"]
    lines += [f"APPEND_TO_REGISTER q{n+j} r1" for j in range(no)]+["REGISTER r1"]
    s0=n+no+peak;s1=s0+1
    loc={};free=list(range(n+no,n+no+peak))
    prev=(0,0)
    def terms(mask,t):
        if mask&1:lines.append(f"X q{t}")
        for i in range(n):
            if mask>>(i+1)&1:lines.append(f"CX q{i} q{t}")
        for j in range(ng):
            if mask>>(n+1+j)&1:lines.append(f"CX q{loc[j]} q{t}")
    def change(pair):
        nonlocal prev
        # Choose control orientation with least immediate transition.
        a,b=pair;pair=min(((a,b),(b,a)),key=lambda p:((prev[0]^p[0]).bit_count()+(prev[1]^p[1]).bit_count(),p))
        terms(prev[0]^pair[0],s0);terms(prev[1]^pair[1],s1);prev=pair
    for j,o in enumerate(chart.outputs):terms(o&((1<<(n+1))-1),n+j)
    for act,i in actions:
        a,b,s=chart.gates[i]
        change((a,b))
        if act=='compute':
            t=free.pop(0);loc[i]=t
            lines.append(f"CCX q{s0} q{s1} q{t}");terms(s,t)
            for j,o in enumerate(chart.outputs):
                if o>>(n+1+i)&1:lines.append(f"CX q{t} q{n+j}")
        else:
            t=loc[i];terms(s,t)
            # prev contains only predecessors; it cannot refer to this
            # product, so its physical slot may be recycled immediately.
            if measurement_cleanup:lines += [f"HMR q{t} b{i}",f"CZ q{s0} q{s1} if b{i}"]
            else:lines.append(f"CCX q{s0} q{s1} q{t}")
            del loc[i];free.append(t);free.sort()
    terms(prev[0],s0);terms(prev[1],s1)
    assert not loc
    return "\n".join(lines)+"\n",dict(total_qubits=n+no+peak+2,toffoli_like=ng if measurement_cleanup else 2*ng,measurement_bits=ng if measurement_cleanup else 0,peak_live_products=peak)

def live_peak(chart):
    """Exact peak under the eager no-recomputation schedule."""
    n=chart.n;ng=len(chart.gates)
    parents=[];uses=[0]*ng
    for i,(a,b,s) in enumerate(chart.gates):
        m=a|b|s; p=[j for j in range(i) if m>>(n+1+j)&1]
        parents.append(p)
        for j in p:uses[j]+=1
    live=set();peak=0
    for i in range(ng):
        live.add(i);peak=max(peak,len(live))
        while True:
            dead=[j for j in live if uses[j]==0]
            if not dead:break
            j=max(dead);live.remove(j)
            for k in parents[j]:uses[k]-=1
    assert not live
    return peak

def optimize_joint(chart, seed=83021, sweeps=12, random_masks=64):
    """Same exact triangular changes, prioritizing live-product peak."""
    rng=random.Random(seed);current=chart;history=[];probes=0
    def objective(c):return live_peak(c),cost(c)
    for sweep in range(sweeps):
        before=objective(current)
        order=list(range(len(current.gates)));rng.shuffle(order)
        for i in order:
            n=current.n+1+i
            masks={1<<j for j in range(n)}
            masks.update((1<<j)|(1<<k) for j in range(n)for k in range(j))
            masks.update(rng.randrange(1,1<<n)for _ in range(random_masks))
            best=current;bc=objective(best)
            for m in sorted(masks):
                c=rebase(current,i,m);v=objective(c);probes+=1
                if v<bc:best,bc=c,v
            current=best
        after=objective(current);history.append((before,after))
        if after==before:break
    return current,dict(initial=objective(chart),final=objective(current),sweeps=history,proposals=probes)

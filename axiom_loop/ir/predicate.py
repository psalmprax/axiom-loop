"""Independent flag-pebble model of a disclosed external 12-bit zero-test scheme.

Each leaf represents a *predicate* [12-bit register == 0], not raw quantum
wires. Counts use the public source contracts: zero_xor 11 T/10 work,
phase repayment 10 T/10 work. A leaf erased in X basis contributes a sign
(-1)^(r*f); immediately repaying that same predicate cancels it branchwise.
No external code imported, nor actual whole decoder modified.
"""


def plan(recompute):
    p=[]
    def make(q):p.append(('make',q))
    def erase(q):p.append(('erase',q))
    def aggregate(a,b,q):p.append(('alloc',q));p.append(('and',a,b,q))
    def clear(a,b,q):p.append(('and',a,b,q));p.append(('free',q))
    make('a0');make('a1');aggregate('a0','a1','A')
    if recompute:erase('a1');erase('a0')
    make('b0');make('b1');aggregate('b0','b1','B')
    p.extend([('x','B'),('and','A','B','out'),('x','B')])
    clear('b0','b1','B');erase('b1');erase('b0')
    if recompute:make('a0');make('a1')
    clear('a0','a1','A');erase('a1');erase('a0')
    return tuple(p)


def run(actions, predicates, target, measured):
    bits={'out':target};peak=0;cost=0;phase=0;j=0
    def alloc(q):
        if q in bits:raise ValueError('double allocation')
        bits[q]=0
    def observe(work=0):
        nonlocal peak
        peak=max(peak,len(bits)-1+work) # exclude pre-existing target
    for op,*args in actions:
        q=args[-1]
        if op=='make':
            alloc(q);observe(10);bits[q]^=predicates[q];cost+=11
        elif op=='erase':
            if bits[q]!=predicates[q]:raise ValueError('wrong predicate repayment')
            observe(10);r=measured>>j&1;j+=1
            phase^=r*bits[q];phase^=r*predicates[q];del bits[q];cost+=10
        elif op=='alloc':alloc(q);observe()
        elif op=='free':
            if bits[q]:raise ValueError('dirty free')
            del bits[q]
        elif op=='and':bits[q]^=bits[args[0]]&bits[args[1]];cost+=1
        elif op=='x':bits[q]^=1
        else:raise ValueError('unsupported action')
    if set(bits)!={'out'} or measured>=1<<j: raise ValueError('unrestored flag or invalid outcome')
    return bits['out'],phase,peak,cost,j


def verify(recompute):
    from itertools import product
    actions=plan(recompute);n=sum(a[0]=='erase' for a in actions);checked=0;bounds=set()
    for a0,a1,b0,b1,target in product((0,1),repeat=5):
        predicates=dict(a0=a0,a1=a1,b0=b0,b1=b1);expected=target^(a0&a1&(1^(b0&b1)))
        for m in range(1<<n):
            out,phase,peak,cost,nn=run(actions,predicates,target,m)
            if out!=expected or phase or n!=nn:raise ValueError('branch counterexample')
            checked+=1;bounds.add((peak,cost))
    if len(bounds)!=1: raise ValueError('resource mismatch')
    peak,cost=bounds.pop()
    return {'status':'EXACT_ABSTRACT_PREDICATE_BRANCHES','peak_local_workspace_excluding_target':peak,'costed_toggles':cost,'branch_assignments':checked,'hmr_outcomes_per_assignment':1<<n,'actions':actions}

"""Direct sparse syndrome phase lookup.
Only outputs a phase, never stores the decoded error word. A truth table is
supplied for the full valid syndrome domain; other states have unspecified
phase but their quantum registers are still restored.
"""
from functools import lru_cache

def decision_tree(table,width):
    """Exact minimum-depth split for <=8 inputs, greedy beyond that.
    The number of valid syndromes is still exponential in correction size.
    """
    if not table or any(x<0 or x>=1<<width or v<0 for x,v in table.items()):
        raise ValueError("invalid truth table")
    pairs=tuple(sorted(table.items()))
    @lru_cache(None)
    def rec(ids,remaining):
        p={pairs[i][1] for i in ids}
        if len(p)==1:return (0,0,('leaf',next(iter(p))))
        best=None
        order=remaining
        if width>8:
            # Greedy balanced split bounds compiler resources for larger domains.
            options=[(abs(len(ids)-2*sum(bool(pairs[i][0]>>q&1) for i in ids)),q) for q in remaining if 0<sum(bool(pairs[i][0]>>q&1) for i in ids)<len(ids)]
            order=(min(options)[1],) if options else ()
        for bit in order:
            lo=tuple(i for i in ids if not (pairs[i][0]>>bit&1));hi=tuple(i for i in ids if pairs[i][0]>>bit&1)
            if not lo or not hi:continue
            rem=tuple(x for x in remaining if x!=bit)
            d1,c1,t1=rec(lo,rem);d2,c2,t2=rec(hi,rem)
            cand=(max(d1,d2)+1,c1+c2+1,('split',bit,t1,t2))
            if best is None or cand[:2]<best[:2]:best=cand
        if best is None:raise ArithmeticError("inconsistent truth table")
        return best
    return rec(tuple(range(len(pairs))),tuple(range(width)))

def compile_phase_lookup(table,b,ns,m):
    """Compile with MBUC clean prefix flags, exact measurement corrections."""
    width=b*ns;depth,branches,tree=decision_tree(table,width)
    lines=[]
    for i in range(ns):
        lines.extend(f'APPEND_TO_REGISTER q{i*b+j} r{i}' for j in range(b));lines.append(f'REGISTER r{i} "S{i}"')
    for i in range(m):
        lines.extend(f'APPEND_TO_REGISTER b{i*b+j} r{ns+i}' for j in range(b));lines.append(f'REGISTER r{ns+i} "E{i}"')
    def phase(mask,ctrl):
        if mask>> (m*b):raise ValueError("phase mask exceeds classical register width")
        for bit in range(m*b):
            if mask>>bit&1:lines.append(f'Z q{ctrl} if b{bit}' if ctrl is not None else f'NEG if b{bit}')
    def walk(t,ctrl,k):
        if t[0]=='leaf':phase(t[1],ctrl);return
        _,q,lo,hi=t
        if ctrl is None:
            lines.append(f'X q{q}');walk(lo,q,k);lines.append(f'X q{q}');walk(hi,q,k);return
        a=width+k
        lines.append(f'X q{q}');lines.append(f'CCX q{ctrl} q{q} q{a}');lines.append(f'X q{q}')
        walk(lo,a,k+1);lines.append(f'CX q{ctrl} q{a}');walk(hi,a,k+1)
        lines.append(f'HMR q{a} b{m*b+k}');lines.append(f'CZ q{ctrl} q{q} if b{m*b+k}')
    walk(tree,None,0)
    return lines,dict(valid_syndromes=len(table),depth=depth,branch_nodes=branches,qubits=width+max(0,depth-1),toffoli_like=max(0,branches-1))

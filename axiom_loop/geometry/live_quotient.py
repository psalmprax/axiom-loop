"""Dynamic live quotient lowering with exact phase-paid coordinate retirement.

Each live bit denotes a Boolean truth vector, and the original dirty output
register is never used as workspace. A retirement changes the live affine
basis, measures one coordinate, and pays its precise conditional phase using
a quadratic representation over retained coordinates. All masks are checked
on the entire finite input domain, not inferred from samples.
"""
from collections import Counter
from itertools import combinations
import random,re
from .charts import Basis,combine,truth

class Refusal(Exception):pass

def coord(values,v):
    residue,m=Basis(values).reduce(v)
    if residue:raise Refusal("required coordinate absent")
    return m

def nullspace(rows,n):
    """Orthogonal complement of coordinate row constraints."""
    piv=Basis(rows).rows;out=[]
    for i in range(n):
        if i in piv:continue
        h=1<<i
        for k in sorted(piv):
            if (h&piv[k][0]).bit_count()%2:h^=1<<k
        assert all(not(h&r).bit_count()%2 for r in rows)
        out.append(h)
    return out

def functions(chart):
    v=truth(chart.n);f=[]
    for a,b,s in chart.gates:
        aa,bb,ss=(combine(v,m)for m in(a,b,s))
        f.append((aa,bb,ss));v.append((aa&bb)^ss)
    return v,f

def future_required(chart,values,stage):
    # Future gate controls restricted to coordinates already generated.
    # This conservative sufficient set avoids presuming future recomputation.
    k=chart.n+1+stage
    mask=(1<<k)-1
    return list(dict.fromkeys(combine(values[:k],m&mask)
        for g in chart.gates[stage:] for m in g if m&mask))

def candidates(vals,required,rng,limit,n):
    b=Basis(vals)
    rows=[1<<i for i in range(n+1)]
    for x in required:
        r,m=b.reduce(x)
        if r:raise Refusal("future invariant lost")
        rows.append(m)
    ns=nullspace(rows,len(vals));size=(1<<len(ns))-1
    if not size:return []
    if size<=limit:
        hs=[combine(ns,i)for i in range(1,size+1)]
    else:
        hs=set(ns)
        hs.update(a^b for a,b in combinations(ns,2))
        while len(hs)<limit:hs.add(combine(ns,rng.randrange(1,size+1)))
        hs=list(hs)
    # Low support first; random tie order gives a reproducible portfolio.
    rng.shuffle(hs);hs.sort(key=int.bit_count)
    return hs[:limit]

def frames(vals,h,p):
    pivot=vals[p]
    return [v^(pivot if h>>i&1 else 0)for i,v in enumerate(vals)if i!=p]

def witness(k,target,preferred,max_products,rng=None):
    """Express target modulo retained space as XOR of actual products.

    Complete for the linear span of all pairwise basis products, subject to
    witness size cap and chosen elimination order. Product controls themselves
    may be affine combinations of retained coordinates.
    """
    s=Basis(k);goal,_=s.reduce(target)
    if not goal:return ([],coord(k,target))
    opts={}
    def add(a,b):
        aa,bb=combine(k,a),combine(k,b)
        prod=aa&bb;r,_=s.reduce(prod)
        if not r:return
        weight=a.bit_count()+b.bit_count()
        old=opts.get(r)
        if old is None or weight<old[0]:opts[r]=(weight,a,b,prod)
    for x,y in preferred:
        a,am=s.reduce(x);b,bm=s.reduce(y)
        if not(a or b):add(am,bm)
    for i,j in combinations(range(1,len(k)),2):add(1<<i,1<<j)
    if goal in opts:
        _,a,b,p=opts[goal]
        return ([(a,b)],coord(k,target^p))
    if max_products==1:return None
    opts=list(opts.items())
    if rng:rng.shuffle(opts)
    opts.sort(key=lambda t:t[1][0])
    q=Basis();selections=[];result=None
    for r,(_,a,b,p) in opts:
        if q.add(r,1<<len(selections)):
            selections.append((a,b,p))
        res,m=q.reduce(goal)
        if not res:
            take=[x for i,x in enumerate(selections)if m>>i&1]
            if len(take)<=max_products:
                products=[(a,b)for a,b,p in take];v=target
                for _,_,p in take:v^=p
                result=(products,coord(k,v))
            break
    return result

def one_product(k,target,preferred,limit=96):
    """Exact right-kernel solve for alternative factors modulo retained span.
    Left directions are bounded; returned affine/product identity is exact.
    """
    quick=witness(k,target,preferred,1)
    if quick is not None and quick[0]:return quick
    B=Basis(k);goal,_=B.reduce(target)
    if not goal:return None
    lefts=set(1<<i for i in range(1,len(k)))
    for a,b in preferred:
        for x in(a,b):
            r,m=B.reduce(x)
            if not r and m&~1:lefts.add(m&~1)
    lefts.update((1<<i)|(1<<j)for i,j in combinations(range(1,len(k)),2))
    for a in sorted(lefts,key=lambda x:(x.bit_count(),x))[:limit]:
        x=combine(k,a);R=Basis()
        for j in range(1,len(k)):
            r,_=B.reduce(x&k[j]);R.add(r,1<<j)
        r,b=R.reduce(goal)
        if r:continue
        z=x&combine(k,b)
        return ([(a,b)],coord(k,target^z))
    return None

def quadratic_terms(a,b):
    """ANF of two affine masks; constant coordinate is bit zero."""
    linear=(a&b) ^ ((b&~1)if a&1 else 0) ^ ((a&~1)if b&1 else 0)
    pairs=set()
    for i in range(1,max(a.bit_length(),b.bit_length())):
        for j in range(i+1,max(a.bit_length(),b.bit_length())):
            if ((a>>i&1)&(b>>j&1))^((a>>j&1)&(b>>i&1)):pairs.add((i,j))
    return linear,pairs

def factor_quadratic(products,linear=0):
    """Exact symplectic normal form of an affine quadratic polynomial.

    Splits off a hyperbolic plane each iteration; the number of products is
    half the polar matrix rank, optimal for this symbolic quadratic form.
    """
    pairs=set()
    for a,b in products:
        l,p=quadratic_terms(a,b);linear^=l;pairs.symmetric_difference_update(p)
    out=[]
    while pairs:
        options=[]
        for i,j in pairs:
            a=1<<i;b=1<<j
            for x,y in pairs:
                if x==j and y!=i:a^=1<<y
                elif y==j and x!=i:a^=1<<x
                if x==i and y!=j:b^=1<<y
                elif y==i and x!=j:b^=1<<x
            options.append((a.bit_count()+b.bit_count(),i,j,a,b))
        _,i,j,a,b=min(options);l,p=quadratic_terms(a,b)
        linear^=l;pairs.symmetric_difference_update(p)
        assert not any(i in t or j in t for t in pairs)
        out.append((a,b))
    return out,linear

def cleanup_chart(k,n,max_terms=64,preferred=(),sparse=False):
    """Quadratic closure inside K, returning an exact cleanup construction.

    A retained space is cleanable if generated from affine inputs by XORs
    of pair products of previously generated values. Unlike an AND circuit,
    each coordinate is allowed several products: measurement erases it and
    a product sum pays its branch phase with only conditional CZs.
    """
    K=Basis(k);v=truth(n);G=Basis(v);gates=[]
    if any(K.reduce(x)[0]for x in v):raise Refusal("missing inputs")
    while len(v)<len(k):
        old=len(v);ext=Basis();prods=[];added=[]
        if sparse:
            B=Basis(v);lefts=set(1<<j for j in range(1,old))
            lefts.update((1<<i)|(1<<j)for i,j in combinations(range(1,old),2))
            for x,y in preferred:
                ra,a=B.reduce(x);rb,b=B.reduce(y)
                if not ra:lefts.add(a)
                if not rb:lefts.add(b)
                if ra or rb:continue
                q=x&y
                if not K.reduce(q)[0]and G.add(q):
                    added.append(q);gates.append(((a,b),))
            if added:v.extend(added);continue
            for a in sorted(lefts,key=lambda x:(x.bit_count(),x)):
                if not a:continue
                x=combine(v,a);ker=Basis()
                for j in range(1,old):
                    q=x&v[j];r,_=K.reduce(q);r,m=ker.reduce(r,1<<j)
                    if r:ker.add(r,m);continue
                    z=x&combine(v,m)
                    if G.add(z):
                        assert not K.reduce(z)[0]
                        added.append(z);gates.append(((a,m),))
                if added:break
            if added:v.extend(added);continue
        for i,j in combinations(range(1,old),2):
            z=v[i]&v[j];r,_=K.reduce(z);m=1<<len(prods)
            prods.append((i,j,z))
            r,m=ext.reduce(r,m)
            if r:ext.add(r,m);continue
            if m.bit_count()>max_terms:continue
            selected=[prods[t]for t in range(len(prods))if m>>t&1]
            new=0
            for _,_,x in selected:new^=x
            if G.add(new):
                assert not K.reduce(new)[0]
                added.append(new);gates.append(tuple((1<<a,1<<b)for a,b,_ in selected))
        if not added:return None
        v.extend(added)
    assert len(v)==len(k)
    return v,gates

def align_controls(a,b,slots):
    """Align two independent affine forms onto two existing physical bits.

    Return shortest-pivot local parity transform (within all invertible
    two-column minors), with no scratch. All alignment operations are
    reversed after CCX/CZ, preserving the original coordinates.
    """
    from collections import deque
    mats={(1,2):()};queue=deque([(1,2)])
    while queue:
        x,y=queue.popleft()
        for op,nxt in [(0,(x,x^y)),(1,(x^y,y))]:
            if nxt not in mats:mats[nxt]=mats[x,y]+(op,);queue.append(nxt)
    best=None
    for p,q in combinations(range(1,len(slots)),2):
        u=((a>>p)&1)|(((a>>q)&1)<<1);v=((b>>p)&1)|(((b>>q)&1)<<1)
        if (u,v)not in mats:continue
        ops=[]
        for op in mats[u,v]:
            c,t=(p,q)if op==0 else(q,p);ops.append(f"CX q{slots[c]} q{slots[t]}")
        for m,t in ((a,p),(b,q)):
            if m&1:ops.append(f"X q{slots[t]}")
            for j in range(1,len(slots)):
                if j not in(p,q)and m>>j&1:ops.append(f"CX q{slots[j]} q{slots[t]}")
        candidate=(len(ops),p,q,ops)
        if best is None or candidate<best:best=candidate
    if best is None:raise Refusal("dependent affine control forms")
    _,p,q,ops=best
    return slots[p],slots[q],ops

def align_joint(products,slots,seed=7319):
    """Align the independent hyperbolic factors together, without scratch.

    Complete to an invertible affine basis, synthesize with row elimination,
    and reverse the transform after all conditional CZs.
    """
    forms=[m for pair in products for m in pair]
    d=len(slots)-1;rank=Basis([m&~1 for m in forms])
    if len(rank)!=len(forms):return None
    rng=random.Random(seed);best=None
    for attempt in range(8):
        B=Basis([m&~1 for m in forms]);order=list(range(1,d+1))
        if attempt:rng.shuffle(order)
        keep=[]
        for j in order:
            if B.add(1<<j):keep.append(j)
        pos=[j for j in range(1,d+1)if j not in keep]
        assert len(pos)==len(forms) and len(B)==d
        # Find a simple deterministic row assignment preferring existing pivots.
        assignment=[];remaining=pos[:]
        for m in forms:
            j=min(remaining,key=lambda q:(not bool(m>>q&1),q))
            assignment.append(j);remaining.remove(j)
        rows=[1<<i for i in range(d+1)]
        for m,j in zip(forms,assignment):rows[j]=m
        ops=[]
        for col in range(1,d+1):
            p=next(j for j in range(col,d+1)if rows[j]>>col&1)
            if p!=col:
                rows[p],rows[col]=rows[col],rows[p]
                ops += [f"CX q{slots[p]} q{slots[col]}",f"CX q{slots[col]} q{slots[p]}",f"CX q{slots[p]} q{slots[col]}"]
            for j in range(1,d+1):
                if j!=col and rows[j]>>col&1:
                    rows[j]^=rows[col];ops.append(f"CX q{slots[col]} q{slots[j]}")
        for j in range(1,d+1):
            assert rows[j] in(1<<j,(1<<j)|1)
            if rows[j]&1:ops.append(f"X q{slots[j]}")
        ops.reverse()
        pairs=[(slots[assignment[i]],slots[assignment[i+1]])for i in range(0,len(assignment),2)]
        key=(len(ops),pairs,ops)
        if best is None or key<best:best=key
    return best[1],best[2]

def compile_quotient(chart,seed=91021,*,max_products=16,limit=64,
                     overwrite=True,early=True,phase_budget=1000,certified=True,parity_mode="inplace",guard_intermediate=True,direct_outputs=True,joint_phase=True,relax_stages=(),reexpress=False):
    if parity_mode not in ("inplace","scratch"):raise ValueError("parity mode")
    if not 1<=chart.n<=6 or not chart.outputs or not chart.gates or len(chart.gates)>40:raise ValueError("chart domain")
    if any(not isinstance(m,int) or not 0<=m<1<<(chart.n+1+i) for i,g in enumerate(chart.gates)for m in g):raise ValueError("noncausal gate")
    if any(not isinstance(m,int)or not 0<=m<1<<(chart.n+1+len(chart.gates))for m in chart.outputs):raise ValueError("output mask")
    if max_products<1 or limit<1 or phase_budget<0:raise ValueError("search budget")
    rng=random.Random(seed);n=chart.n;no=len(chart.outputs);ng=len(chart.gates)
    values,fs=functions(chart);vals=list(values[:n+1])
    slots=[None]+list(range(n));free=list(range(n+no,n+no+ng))
    s0=n+no+ng;s1=s0+1
    lines=[f"APPEND_TO_REGISTER q{i} r0" for i in range(n)]+["REGISTER r0"]
    lines +=[f"APPEND_TO_REGISTER q{n+j} r1"for j in range(no)]+["REGISTER r1"]
    max_slot=n+no-1;measure=0;counts=Counter();ledger=[];peak=0;phase_terms=0
    def terms(mask,t,ss=None):
        ss=slots if ss is None else ss
        if mask&1:lines.append(f"X q{t}")
        for i in range(1,len(ss)):
            if mask>>i&1:lines.append(f"CX q{ss[i]} q{t}")
    def product(a,b,t,ss=None,bit=None):
        # Both controls are fully restored. If t is an overwritten live
        # wire, a and b are expressed in the retained frame excluding t.
        ss=slots if ss is None else ss
        if parity_mode=="inplace":
            p,q,undo=align_controls(a,b,ss)
            if bit is None and t in(p,q):raise Refusal("control target alias")
            lines.extend(undo)
        else:
            start=len(lines);terms(a,s0,ss);terms(b,s1,ss);undo=lines[start:];p,q=s0,s1
        lines.append(f"CCX q{p} q{q} q{t}"if bit is None else f"CZ q{p} q{q} if b{bit}")
        lines.extend(reversed(undo))
    def phase_all(products,t,ss,bit):
        if joint_phase and parity_mode=="inplace" and len(products)>1:
            individual=[]
            for a,b in products:
                p,q,ops=align_controls(a,b,ss)
                individual.extend(ops+[f"CZ q{p} q{q} if b{bit}"]+list(reversed(ops)))
            joint=align_joint(products,ss)
            if joint is not None:
                pairs,ops=joint
                alternative=ops+[f"CZ q{p} q{q} if b{bit}"for p,q in pairs]+list(reversed(ops))
                if len(alternative)<len(individual):
                    counts["joint_phase_align"]+=1;lines.extend(alternative);return
            lines.extend(individual);return
        for a,b in products:product(a,b,t,ss,bit)
    def emit_outputs(mask,i):
        for j,o in enumerate(chart.outputs):
            if o>>i&1:terms(mask,n+j)
    # Initial affine output.
    for j,o in enumerate(chart.outputs):terms(o&((1<<(n+1))-1),n+j)
    def transform(h,p):
        for i in range(n+1,len(vals)):
            if i!=p and h>>i&1:
                lines.append(f"CX q{slots[p]} q{slots[i]}");vals[i]^=vals[p]
    closure_cache={}
    def cleanable(k,stage):
        if not certified or not guard_intermediate or stage in relax_stages:return True
        key=Basis(k).key()
        if key not in closure_cache:
            counts["closure_checks"]+=1
            closure_cache[key]=cleanup_chart(k,n,max_products) is not None
        return closure_cache[key]
    def erasures(stage,force=False):
        nonlocal measure,phase_terms
        req=future_required(chart,values,stage)
        while len(vals)>n+1:
            hs=candidates(vals,req,rng,limit,n)
            if not hs:break
            opts=[]
            for h in hs:
                for p in range(n+1,len(vals)):
                    if not h>>p&1:continue
                    k=frames(vals,h,p)
                    w=witness(k,vals[p],[(a,b)for a,b,s in fs[:stage]],max_products,rng)
                    counts["retirement_trials"]+=1
                    if w is None or not cleanable(k,stage):continue
                    products,linear=w
                    if len(products)>1:products,linear=factor_quadratic(products,linear)
                    if phase_terms+len(products)>phase_budget:continue
                    cost=(h.bit_count()-1)+linear.bit_count()+sum(2*(a.bit_count()+b.bit_count())+1 for a,b in products)
                    opts.append((len(products),cost,h,p,products,linear))
                # Prefer cheap single-term witnesses; stop searching when
                # sufficient candidates exist. Force still uses same finite cap.
                if len(opts)>=8:break
            if not opts:break
            _,_,h,p,products,linear=min(opts)
            old=len(vals);before=vals[p];transform(h,p)
            t=slots[p];k=vals[:p]+vals[p+1:];ks=slots[:p]+slots[p+1:]
            check=combine(k,linear)
            for a,b in products:check^=combine(k,a)&combine(k,b)
            assert check==before
            terms(linear,t,ks);lines.append(f"HMR q{t} b{measure}")
            phase_all(products,t,ks,measure)
            del vals[p];del slots[p];free.append(t);free.sort()
            measure+=1;phase_terms+=len(products);counts["retired"]+=1
            if h.bit_count()>1:counts["mixed_retirement"]+=1
            ledger.append(dict(stage=stage,kind="retire",before=old-n-1,after=old-n-2,h=h,pivot=p,products=len(products),target=before,retained=k,linear=linear,factors=products))
            if force and len(vals)==n+1:break
    for i,(a,b,shift) in enumerate(fs):
        g=values[n+1+i];base=Basis(vals);req=future_required(chart,values,i+1)
        if not base.reduce(g)[0]:
            emit_outputs(coord(vals,g),n+1+i);counts["affine_reuse"]+=1
            if early:erasures(i+1)
            continue
        if direct_outputs and all(not base.reduce(v)[0]for v in req):
            # The entire future prefix lies in the existing live space:
            # this product has no future independent coordinate. Deliver
            # its output contribution directly into the dirty XOR word.
            outs=[j for j,o in enumerate(chart.outputs)if o>>(n+1+i)&1]
            if outs:
                p=n+outs[0]
                for j in outs[1:]:lines.append(f"CX q{p} q{n+j}")
                product(coord(vals,a),coord(vals,b),p);terms(coord(vals,shift),p)
                for j in reversed(outs[1:]):lines.append(f"CX q{p} q{n+j}")
                counts["ccx"]+=1;counts["direct_output"]+=1
            else:counts["omitted_dead"]+=1
            if early:erasures(i+1)
            continue
        moved=False
        if overwrite and len(vals)>n+1:
            ext=vals+[g]
            hs=candidates(ext,req+[a,b,shift],rng,limit,n)
            for h in hs:
                if not(h>>(len(ext)-1)&1):continue
                pivots=[p for p in range(n+1,len(vals))if h>>p&1]
                if not pivots:continue
                p=min(pivots);k=frames(vals,h,p)
                # Retained frame contains all three gate operands by construction.
                if any(Basis(k).reduce(v)[0]for v in(a,b,shift)):continue
                before=vals[p]
                if not cleanable(k+[before^g],i+1):continue
                transform(h,p);ks=slots[:p]+slots[p+1:]
                t=slots[p]
                for j,o in enumerate(chart.outputs):
                    if o>>(n+1+i)&1:lines.append(f"CX q{t} q{n+j}")
                product(coord(k,a),coord(k,b),t,ks);terms(coord(k,shift),t,ks)
                for j,o in enumerate(chart.outputs):
                    if o>>(n+1+i)&1:lines.append(f"CX q{t} q{n+j}")
                vals[p]^=g;counts["overwrite"]+=1;counts["ccx"]+=1
                ledger.append(dict(stage=i+1,kind="overwrite",h=h,pivot=p,before=before,after=vals[p],product=g,retained=k))
                moved=True;break
        if not moved and overwrite and reexpress and len(vals)>n+1:
            ext=vals+[g]
            hs=candidates(ext,req,rng,limit,n)
            for h in hs:
                if not(h>>(len(ext)-1)&1):continue
                for p in (j for j in range(n+1,len(vals))if h>>j&1):
                    k=frames(vals,h,p);before=vals[p]
                    counts["reexpression_trials"]+=1
                    w=one_product(k,g,[(x,y)for x,y,s in fs[:i+1]])
                    if not w or not cleanable(k+[before^g],i+1):continue
                    ((aa,bb),),lin=w
                    assert (combine(k,aa)&combine(k,bb))^combine(k,lin)==g
                    transform(h,p);ks=slots[:p]+slots[p+1:];t=slots[p]
                    for j,o in enumerate(chart.outputs):
                        if o>>(n+1+i)&1:lines.append(f"CX q{t} q{n+j}")
                    product(aa,bb,t,ks);terms(lin,t,ks)
                    for j,o in enumerate(chart.outputs):
                        if o>>(n+1+i)&1:lines.append(f"CX q{t} q{n+j}")
                    vals[p]^=g;counts["overwrite"]+=1;counts["reexpressed"]+=1;counts["ccx"]+=1
                    ledger.append(dict(stage=i+1,kind="reexpressed_overwrite",h=h,pivot=p,before=before,after=vals[p],product=g,retained=k,factors=[aa,bb],linear=lin))
                    moved=True;break
                if moved:break
        if not moved:
            ma,mb,ms=(coord(vals,v)for v in(a,b,shift))
            t=free.pop(0);max_slot=max(max_slot,t)
            product(ma,mb,t);terms(ms,t)
            vals.append(g);slots.append(t);counts["allocated"]+=1;counts["ccx"]+=1
            emit_outputs(1<<(len(vals)-1),n+1+i)
        peak=max(peak,len(vals)-n-1)
        if early:erasures(i+1)
        if any(Basis(vals).reduce(v)[0]for v in req):raise Refusal("lost future controls")
    if certified:
        # Construct an explicit quadratic cleanup chart for the last live
        # space, then exactly rebase physical wires by reversible row ops.
        cleanup=cleanup_chart(vals,n,max_products,[(a,b)for a,b,s in fs],sparse=True)
        if cleanup is None:cleanup=cleanup_chart(vals,n,max_products)
        if cleanup is None:raise Refusal("final quadratic closure failed")
        target,gates=cleanup;d=len(vals)
        rows=[coord(vals,x)for x in target];ops=[]
        for i in range(n+1,d):
            p=next(j for j in range(i,d)if rows[j]>>i&1)
            if p!=i:
                rows[i],rows[p]=rows[p],rows[i]
                ops += [f"CX q{slots[i]} q{slots[p]}",f"CX q{slots[p]} q{slots[i]}",f"CX q{slots[i]} q{slots[p]}"]
            for j in range(n+1,d):
                if j!=i and rows[j]>>i&1:
                    rows[j]^=rows[i];ops.append(f"CX q{slots[i]} q{slots[j]}")
        for i in range(n+1,d):
            row=rows[i]^(1<<i)
            assert row<(1<<(n+1))
            if row&1:ops.append(f"X q{slots[i]}")
            for j in range(1,n+1):
                if row>>j&1:ops.append(f"CX q{slots[j]} q{slots[i]}")
        # Undo elimination: original frame -> target frame.
        lines.extend(reversed(ops));vals[:]=target
        for i in reversed(range(len(gates))):
            idx=n+1+i;ss=slots[:idx];t=slots[idx]
            products,linear=factor_quadratic(gates[i]);terms_count=len(products)
            p=vals[idx];check=combine(vals[:idx],linear)
            for a,b in products:check^=combine(vals[:idx],a)&combine(vals[:idx],b)
            assert check==p
            terms(linear,t,ss)
            if phase_terms+terms_count>phase_budget:raise Refusal("phase budget")
            lines.append(f"HMR q{t} b{measure}")
            phase_all(products,t,ss,measure)
            p=vals.pop();slots.pop();measure+=1;phase_terms+=terms_count;counts["retired"]+=1
            ledger.append(dict(stage=ng,kind="closure_retire",target=p,retained=vals[:],factors=products,linear=linear,products=terms_count))
    else:erasures(ng,True)
    if len(vals)!=n+1:raise Refusal(f"cleanup stalled with {len(vals)-n-1} products")
    # Compact the two symbolic parity scratch addresses above the actual
    # allocated high-water mark, not above the original gate count.
    final_s0=max_slot+1;final_s1=max_slot+2
    pat=re.compile(r"\bq(\d+)\b")
    lines=[pat.sub(lambda m:"q"+str({s0:final_s0,s1:final_s1}.get(int(m[1]),int(m[1]))),l)for l in lines]
    text="\n".join(lines)+"\n"
    return text,dict(total_qubits=final_s1+1 if parity_mode=="scratch" else max_slot+1,toffoli_like=counts["ccx"],
        measurement_bits=measure,peak_live_products=peak,phase_terms=phase_terms,
        counts=dict(counts),ledger=ledger,seed=seed,limit=limit,max_products=max_products,
        overwrite=overwrite,early=early,phase_budget=phase_budget,certified=certified,parity_mode=parity_mode,guard_intermediate=guard_intermediate,direct_outputs=direct_outputs,joint_phase=joint_phase,relax_stages=list(relax_stages),reexpress=reexpress)
